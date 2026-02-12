# d:\JARVIS\refactor_structure.ps1

Write-Host "Creating directories..."
New-Item -ItemType Directory -Force -Path "d:\JARVIS\scripts"
New-Item -ItemType Directory -Force -Path "d:\JARVIS\data"
New-Item -ItemType Directory -Force -Path "d:\JARVIS\tests"
New-Item -ItemType Directory -Force -Path "d:\JARVIS\src\assistant_app\models"
New-Item -ItemType Directory -Force -Path "d:\JARVIS\src\assistant_app\controllers"
New-Item -ItemType Directory -Force -Path "d:\JARVIS\src\assistant_app\core"
New-Item -ItemType Directory -Force -Path "d:\JARVIS\src\assistant_app\legacy_flet"
New-Item -ItemType Directory -Force -Path "d:\JARVIS\scripts\scrapers"

Write-Host "Moving Root Scripts..."
Move-Item "d:\JARVIS\scrape_passmark.py" "d:\JARVIS\scripts\scrapers\manual_passmark.py" -ErrorAction SilentlyContinue
Move-Item "d:\JARVIS\fix_env.py" "d:\JARVIS\scripts\fix_env.py" -ErrorAction SilentlyContinue
Move-Item "d:\JARVIS\verify_full_flow.py" "d:\JARVIS\scripts\verify_full_flow.py" -ErrorAction SilentlyContinue
Move-Item "d:\JARVIS\verify_cuda.py" "d:\JARVIS\scripts\verify_cuda.py" -ErrorAction SilentlyContinue
Move-Item "d:\JARVIS\debug_voice_ux.py" "d:\JARVIS\scripts\debug_voice_ux.py" -ErrorAction SilentlyContinue
Move-Item "d:\JARVIS\debug_html_struct.py" "d:\JARVIS\scripts\debug_html_struct.py" -ErrorAction SilentlyContinue
Move-Item "d:\JARVIS\assistant.db" "d:\JARVIS\data\assistant.db" -ErrorAction SilentlyContinue

Write-Host "Moving API..."
Move-Item "d:\JARVIS\api\api_server.py" "d:\JARVIS\src\assistant_app\controllers\api_server.py" -ErrorAction SilentlyContinue
Move-Item "d:\JARVIS\api\__init__.py" "d:\JARVIS\src\assistant_app\controllers\__init__.py" -ErrorAction SilentlyContinue

Write-Host "Moving Domain -> Models..."
Get-ChildItem "d:\JARVIS\src\assistant_app\domain\*" | Move-Item -Destination "d:\JARVIS\src\assistant_app\models\" -ErrorAction SilentlyContinue

Write-Host "Moving Config -> Core..."
Move-Item "d:\JARVIS\src\assistant_app\config\settings.py" "d:\JARVIS\src\assistant_app\core\settings.py" -ErrorAction SilentlyContinue

Write-Host "Moving DB -> Core..."
Move-Item "d:\JARVIS\src\assistant_app\adapters\persistence\db.py" "d:\JARVIS\src\assistant_app\core\db.py" -ErrorAction SilentlyContinue

Write-Host "Moving GUI -> Legacy Flet..."
Get-ChildItem "d:\JARVIS\src\assistant_app\interfaces\gui\*" | Move-Item -Destination "d:\JARVIS\src\assistant_app\legacy_flet\" -ErrorAction SilentlyContinue

Write-Host "Cleanup..."
Remove-Item "d:\JARVIS\api" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item "d:\JARVIS\src\assistant_app\domain" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item "d:\JARVIS\src\assistant_app\config" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item "d:\JARVIS\src\assistant_app\interfaces\gui" -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "Refactor Structure Complete."
