# VIZU-DEUTSCH 1.1.0: tayyor (imzosiz) APK va AAB'ni imzolaydi. Parol yozish SHART EMAS: u sizning Windows akkauntingizda
# shifrlangan faylda saqlangan (vizu-deutsch-release.pass.dpapi). Parol ekranga chiqmaydi, hech qayerga yozilmaydi.
#   powershell -ExecutionPolicy Bypass -File mobile\sign-release.ps1
param([string]$Folder = 'D:\vz_tmp\work\push-release', [string]$Version = '1.1.0')
$ErrorActionPreference = 'Stop'
$env:JAVA_HOME = 'D:\Android\jdk-21'
$apksigner = 'D:\Android\Sdk\build-tools\36.0.0\apksigner.bat'
$jarsigner = 'D:\Android\jdk-21\bin\jarsigner.exe'
$keyDir = 'D:\Projects\VIZU-Academy\mobile\keys'
if (-not (Test-Path "$keyDir\vizu-deutsch-release.jks")) { $keyDir = 'D:\vz_keys' }
$key = "$keyDir\vizu-deutsch-release.jks"
$passFile = "$keyDir\vizu-deutsch-release.pass.dpapi"

$apkIn = "$Folder\VIZU-DEUTSCH-$Version-web-UNSIGNED.apk"
$aabIn = "$Folder\VIZU-DEUTSCH-$Version-play-UNSIGNED.aab"
$apkOut = "$Folder\VIZU-DEUTSCH-$Version-web-SIGNED.apk"
$aabOut = "$Folder\VIZU-DEUTSCH-$Version-play-SIGNED.aab"

try {
    try {
        $secure = ConvertTo-SecureString (Get-Content $passFile -Raw).Trim()
        $env:VIZU_KEYSTORE_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
    } catch {
        Add-Type -AssemblyName System.Security
        $bytes = [Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($passFile), $null, 'CurrentUser')
        $env:VIZU_KEYSTORE_PASSWORD = [Text.Encoding]::UTF8.GetString($bytes).Trim()
    }

    & $apksigner sign --ks $key --ks-key-alias vizu-deutsch --ks-pass env:VIZU_KEYSTORE_PASSWORD --key-pass env:VIZU_KEYSTORE_PASSWORD --v1-signing-enabled true --v2-signing-enabled true --out $apkOut $apkIn
    if ($LASTEXITCODE -ne 0) { throw 'APK imzolanmadi' }

    Copy-Item $aabIn $aabOut -Force
    & $jarsigner -keystore $key -storepass:env VIZU_KEYSTORE_PASSWORD -keypass:env VIZU_KEYSTORE_PASSWORD -sigalg SHA256withRSA -digestalg SHA-256 $aabOut vizu-deutsch | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'AAB imzolanmadi' }
} finally {
    Remove-Item Env:VIZU_KEYSTORE_PASSWORD -ErrorAction SilentlyContinue
}

Write-Host "`nTAYYOR:`n  $apkOut`n  $aabOut" -ForegroundColor Green
Write-Host "Imzo SHA-256 quyidagicha bo'lishi kerak: EF:1E:4A:05:0C:50:1C:BC:E2:F4:DF:6F:24:48:D9:F3:44:64:FF:36:8B:52:FF:96:68:CE:DC:0B:E5:4E:00:0C"
& $apksigner verify --print-certs $apkOut | Select-String 'SHA-256'
