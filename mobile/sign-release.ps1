# VIZU-DEUTSCH 1.1.0: tayyor (imzosiz) APK va AAB'ni imzolaydi. Parol yozish SHART EMAS: u sizning Windows akkauntingizda
# shifrlangan faylda saqlangan (vizu-deutsch-release.pass.dpapi). Parol ekranga chiqmaydi, hech qayerga yozilmaydi.
#   powershell -ExecutionPolicy Bypass -File mobile\sign-release.ps1
# Nima bo'lganini shu papkadagi sign-release.log ko'rsatadi (unda parol yo'q). Oyna Enter bosilguncha yopilmaydi.
param([string]$Folder = 'D:\vz_tmp\work\push-release', [string]$Version = '1.1.0',
    [string[]]$KeyDirs = @('D:\Projects\VIZU-Academy\mobile\keys', 'D:\vz_keys'),
    [string]$Signer = 'ef1e4a050c501cbce2f4df6f2448d9f34464ff368b52ff9668cedc0be54e000c',
    [switch]$NoPause)
$ErrorActionPreference = 'Stop'
$env:JAVA_HOME = 'D:\Android\jdk-21'
$apksigner = 'D:\Android\Sdk\build-tools\36.0.0\apksigner.bat'
$jarsigner = 'D:\Android\jdk-21\bin\jarsigner.exe'

$apkIn = "$Folder\VIZU-DEUTSCH-$Version-web-UNSIGNED.apk"
$aabIn = "$Folder\VIZU-DEUTSCH-$Version-play-UNSIGNED.aab"
$apkOut = "$Folder\VIZU-DEUTSCH-$Version-web-SIGNED.apk"
$aabOut = "$Folder\VIZU-DEUTSCH-$Version-play-SIGNED.aab"
$log = "$Folder\sign-release.log"

function Write-Step([string]$text, [string]$color = 'Gray') {
    Write-Host $text -ForegroundColor $color
    Add-Content -LiteralPath $log -Value "$(Get-Date -Format s) $text" -Encoding utf8
}
# the key and the password file may sit in different key folders
function Find-KeyFile([string]$name) {
    foreach ($dir in $KeyDirs) { if (Test-Path -LiteralPath "$dir\$name") { return "$dir\$name" } }
    throw "Kalit fayli topilmadi: $name (qidirildi: $($KeyDirs -join ', '))"
}
function Invoke-Tool([string]$what, [scriptblock]$command) {
    $ErrorActionPreference = 'Continue'   # a warning on stderr is not a failure
    $output = & $command 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) { throw "$what bajarilmadi: $($output -join ' ')" }
    $output
}

$ok = $false
try {
    Set-Content -LiteralPath $log -Value "$(Get-Date -Format s) boshlandi" -Encoding utf8
    foreach ($file in $apkIn, $aabIn) { if (-not (Test-Path -LiteralPath $file)) { throw "Fayl topilmadi: $file" } }
    $key = Find-KeyFile 'vizu-deutsch-release.jks'
    $passFile = Find-KeyFile 'vizu-deutsch-release.pass.dpapi'

    Write-Step 'Parol fayli ochilmoqda...'
    try {
        try {
            $secure = ConvertTo-SecureString (Get-Content $passFile -Raw).Trim()
            $env:VIZU_KEYSTORE_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
        } catch {
            Add-Type -AssemblyName System.Security
            $bytes = [Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($passFile), $null, 'CurrentUser')
            $env:VIZU_KEYSTORE_PASSWORD = [Text.Encoding]::UTF8.GetString($bytes).Trim()
        }
    } catch { throw "Parol faylini ochib bo'lmadi (boshqa Windows akkaunti yoki buzilgan fayl)." }

    Write-Step 'APK imzolanmoqda...'
    Invoke-Tool 'APK imzolash' { & $apksigner sign --ks $key --ks-key-alias vizu-deutsch --ks-pass env:VIZU_KEYSTORE_PASSWORD --key-pass env:VIZU_KEYSTORE_PASSWORD --v1-signing-enabled true --v2-signing-enabled true --out $apkOut $apkIn } | Out-Null

    Write-Step 'AAB imzolanmoqda...'
    Copy-Item -LiteralPath $aabIn -Destination "$aabOut.tmp" -Force
    Invoke-Tool 'AAB imzolash' { & $jarsigner -keystore $key -storepass:env VIZU_KEYSTORE_PASSWORD -keypass:env VIZU_KEYSTORE_PASSWORD -sigalg SHA256withRSA -digestalg SHA-256 "$aabOut.tmp" vizu-deutsch } | Out-Null

    $certs = Invoke-Tool 'Imzoni tekshirish' { & $apksigner verify --print-certs $apkOut }
    $found = [regex]::Match(($certs -join "`n"), 'certificate SHA-256 digest:\s*([0-9a-fA-F]+)').Groups[1].Value
    if ($found -ne $Signer) { throw "Imzo boshqa kalitga tegishli: $found (kutilgan: $Signer)" }
    Move-Item -LiteralPath "$aabOut.tmp" -Destination $aabOut -Force
    $ok = $true
    Write-Step "TAYYOR: $apkOut" 'Green'
    Write-Step "TAYYOR: $aabOut" 'Green'
} catch {
    Write-Step "XATO: $($_.Exception.Message)" 'Red'
} finally {
    Remove-Item Env:VIZU_KEYSTORE_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath "$aabOut.tmp" -ErrorAction SilentlyContinue
}
if (-not $NoPause) { Read-Host 'Tugadi. Enter bosing' | Out-Null }
if (-not $ok) { exit 1 }
