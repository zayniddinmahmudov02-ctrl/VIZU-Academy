# VIZU-DEUTSCH: Play AAB'ni imzolash. Parolni faqat siz yozasiz (ekranda ko'rinmaydi, hech qayerga saqlanmaydi).
$ErrorActionPreference = 'Stop'
$env:JAVA_HOME = 'D:\Android\jdk-21'; $env:ANDROID_HOME = 'D:\Android\Sdk'; $env:GRADLE_USER_HOME = 'D:\Android\.gradle'
$env:VIZU_KEYSTORE_PATH = 'D:\Projects\VIZU-Academy\mobile\keys\vizu-deutsch-release.jks'
$env:VIZU_KEY_ALIAS = 'vizu-deutsch'
$pw = Read-Host 'Kalit (keystore) parolini yozing va Enter bosing' -AsSecureString
$env:VIZU_KEYSTORE_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($pw))
$env:VIZU_KEY_PASSWORD = $env:VIZU_KEYSTORE_PASSWORD
Set-Location 'D:\Projects\VIZU-Academy\mobile\android'
.\gradlew.bat bundleRelease "-PvizuVersionCode=4" "-PvizuVersionName=1.0.3" "-PvizuStore=play"
if ($LASTEXITCODE -ne 0) { Write-Host 'XATO: imzolash bo`lmadi (parol noto`g`ri bo`lishi mumkin). Shu oynadagi matnni menga yuboring.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
$out = 'D:\vz_tmp\work\play-release\VIZU-DEUTSCH-1.0.3-play-release-SIGNED.aab'
Copy-Item 'app\build\outputs\bundle\release\app-release.aab' $out -Force
Remove-Item Env:VIZU_KEYSTORE_PASSWORD, Env:VIZU_KEY_PASSWORD
Write-Host "`nTAYYOR: $out" -ForegroundColor Green
Write-Host "Imzo (SHA256) quyidagicha bo'lishi kerak: EF:1E:4A:05:0C:50:1C:BC:E2:F4:DF:6F:24:48:D9:F3:44:64:FF:36:8B:52:FF:96:68:CE:DC:0B:E5:4E:00:0C"
& 'D:\Android\jdk-21\bin\keytool.exe' -printcert -jarfile $out | Select-String 'SHA256'
Read-Host 'Tugadi. Enter bosing'
