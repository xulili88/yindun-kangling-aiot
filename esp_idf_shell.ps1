Set-Location "E:\iot"
powershell -ExecutionPolicy Bypass -NoProfile -NoExit -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; Set-Location 'E:\iot\esp_projects\hello_world_c5'; Write-Host ''; Write-Host 'ESP-IDF v5.5.2 ready. Current project: E:\iot\esp_projects\hello_world_c5'; Write-Host 'Build: idf.py build'; Write-Host 'Flash after connecting board: idf.py -p COMx flash monitor'"
