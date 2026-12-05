from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import Response
from fastapi import status
from fastapi.responses import FileResponse

from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_super_admin

from app.db.session import get_db, release_db

from app.models.user import User

from app.schemas.certificate import (
    CertificateCreate,
    CertificateResponse,
    CertificateUpdate,
)

from app.services.certificate import (
    CertificatePDFService,
    CertificateQRService,
    CertificateService,
    CertificateVerificationService,
)

router = APIRouter(
    prefix="/certificates",
    tags=["Certificates"],
)

PUBLIC_VERIFY_FIELDS = (
    "certificate_number", "verification_code", "provider", "level", "source",
    "lesen_score", "hoeren_score", "schreiben_score", "sprechen_score", "score",
    "issued_at", "is_valid",
)


# ==================================================
# GET ALL CERTIFICATES
# ==================================================

@router.get("")
def get_certificates(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    service = CertificateService(db)

    return service.get_all()


# ==================================================
# USER-CENTRIC VIEW — users with certificates, ordered by count desc
# ==================================================

@router.get("/by-user")
def get_certificates_by_user(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    return CertificateService(db).count_by_user(page=page, page_size=page_size)


@router.get("/by-user/{user_id}")
def get_user_certificate_profile(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    return CertificateService(db).history_with_source(user_id)


# ==================================================
# GET CERTIFICATE
# ==================================================

@router.get("/{certificate_id}")
def get_certificate(
    certificate_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    service = CertificateService(db)

    certificate = service.get(
        certificate_id,
    )

    if not certificate:
        raise HTTPException(
            status_code=404,
            detail="Certificate not found",
        )

    return certificate


# ==================================================
# CREATE CERTIFICATE (manual issuance / correction)
# ==================================================

@router.post(
    "",
    response_model=CertificateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_certificate(
    data: CertificateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    service = CertificateService(db)

    return service.create(data)


# ==================================================
# UPDATE CERTIFICATE (correct metadata)
# ==================================================

@router.put(
    "/{certificate_id}",
    response_model=CertificateResponse,
)
def update_certificate(
    certificate_id: str,
    data: CertificateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    service = CertificateService(db)

    certificate = service.update(
        certificate_id,
        data,
    )

    if not certificate:
        raise HTTPException(
            status_code=404,
            detail="Certificate not found",
        )

    return certificate


# ==================================================
# DELETE CERTIFICATE (revoke)
# ==================================================

@router.delete(
    "/{certificate_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_certificate(
    certificate_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    service = CertificateService(db)

    deleted = service.delete(
        certificate_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Certificate not found",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ==================================================
# VERIFY CERTIFICATE
# ==================================================

@router.get("/verify/{verification_code}")
def verify_certificate(
    verification_code: str,
    db: Session = Depends(get_db),
):
    service = CertificateVerificationService(
        db,
    )

    certificate = service.verify(
        verification_code,
    )

    if not certificate:
        raise HTTPException(
            status_code=404,
            detail="Certificate not found",
        )

    # public endpoint: what a verifier needs, not the internal user id or file paths
    return {field: getattr(certificate, field) for field in PUBLIC_VERIFY_FIELDS}


# ==================================================
# GENERATE PDF
# ==================================================

@router.post("/{certificate_id}/pdf")
def generate_pdf(
    certificate_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    service = CertificateService(db)

    certificate = service.get(
        certificate_id,
    )

    if not certificate:
        raise HTTPException(
            status_code=404,
            detail="Certificate not found",
        )

    pdf_service = CertificatePDFService()

    path = pdf_service.generate(
        certificate,
    )

    certificate.pdf_url = path

    db.commit()

    db.refresh(
        certificate,
    )

    return {
        "message": "PDF generated successfully",
        "pdf_url": path,
    }


# ==================================================
# GENERATE QR
# ==================================================

@router.post("/{certificate_id}/qr")
def generate_qr(
    certificate_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    service = CertificateService(db)

    certificate = service.get(
        certificate_id,
    )

    if not certificate:
        raise HTTPException(
            status_code=404,
            detail="Certificate not found",
        )

    qr_service = CertificateQRService()

    path = qr_service.generate(
        certificate,
    )

    certificate.qr_code_url = path

    db.commit()

    db.refresh(
        certificate,
    )

    return {
        "message": "QR generated successfully",
        "qr_url": path,
    }


# ==================================================
# DOWNLOAD CERTIFICATE
# ==================================================

@router.get("/download/{certificate_id}")
def download_certificate(
    certificate_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    service = CertificateService(db)

    certificate = service.get(
        certificate_id,
    )

    if not certificate:
        raise HTTPException(
            status_code=404,
            detail="Certificate not found",
        )

    if not certificate.pdf_url:
        raise HTTPException(
            status_code=404,
            detail="Certificate PDF not found",
        )

    file_response = FileResponse(
        path=certificate.pdf_url,
        media_type="application/pdf",
        filename=f"{certificate.certificate_number}.pdf",
    )
    release_db(db)  # the pooled DB connection goes back now; get_db would hold it until the whole download has finished
    return file_response