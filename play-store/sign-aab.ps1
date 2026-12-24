# VIZU-DEUTSCH: Play AAB'ni imzolash. Parol yozish SHART EMAS: u sizning Windows akkauntingizda shifrlangan faylda saqlangan
# (mobile\keys\vizu-deutsch-release.pass.dpapi). Skript uni faqat sizning kompyuteringizda, sizning nomingizdan ochadi.
# Parol ekranga chiqmaydi, hech qayerga yozilmaydi.
$ErrorActionPreference = 'Stop'
$env:JAVA_HOME = 'D:\Android\jdk-21'; $env:ANDROID_HOME = 'D:\Android\Sdk'; $env:GRADLE_USER_HOME = 'D:\Android\.gradle'
$env:VIZU_KEYSTORE_PATH = 'D:\Projects\VIZU-Academy\mobile\keys\vizu-deutsch-release.jks'
$env:VIZU_KEY_ALIAS = 'vizu-deutsch'
$passFile = 'D:\Projects\VIZU-Academy\mobile\keys\vizu-deutsch-release.pass.dpapi'
if (-not (Test-Path $passFile)) { $passFile = 'D:\vz_keys\vizu-deutsch-release.pass.dpapi' }
$plain = $null
try {
    $sec = ConvertTo-SecureString (Get-Content $passFile -Raw).Trim()
    $plain = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
} catch {
    try {
        Add-Type -AssemblyName System.Security
        $bytes = [Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($passFile), $null, 'CurrentUser')
        $plain = [Text.Encoding]::UTF8.GetString($bytes).Trim()
    } catch {
        Write-Host 'Parol faylini ochib bo`lmadi (boshqa Windows akkauntmi?). Menga shu xabarni yuboring.' -ForegroundColor Red
        Read-Host 'Enter'; exit 1
    }
}
$env:VIZU_KEYSTORE_PASSWORD = $plain
$env:VIZU_KEY_PASSWORD = $plain
$plain = $null
Set-Location 'D:\Projects\VIZU-Academy\mobile\android'
.\gradlew.bat bundleRelease "-PvizuVersionCode=4" "-PvizuVersionName=1.0.3" "-PvizuStore=play"
$code = $LASTEXITCODE
Remove-Item Env:VIZU_KEYSTORE_PASSWORD, Env:VIZU_KEY_PASSWORD -ErrorAction SilentlyContinue
if ($code -ne 0) { Write-Host 'XATO: imzolash bo`lmadi. Shu oynadagi matnni menga yuboring.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
$out = 'D:\vz_tmp\work\play-release\VIZU-DEUTSCH-1.0.3-play-release-SIGNED.aab'
Copy-Item 'app\build\outputs\bundle\release\app-release.aab' $out -Force
Write-Host "`nTAYYOR: $out" -ForegroundColor Green
Write-Host "Imzo (SHA256) quyidagicha bo'lishi kerak: EF:1E:4A:05:0C:50:1C:BC:E2:F4:DF:6F:24:48:D9:F3:44:64:FF:36:8B:52:FF:96:68:CE:DC:0B:E5:4E:00:0C"
& 'D:\Android\jdk-21\bin\keytool.exe' -printcert -jarfile $out | Select-String 'SHA256'
Read-Host 'Tugadi. Enter bosing'
