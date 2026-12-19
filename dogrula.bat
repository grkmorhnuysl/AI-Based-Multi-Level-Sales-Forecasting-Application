@echo off
setlocal
cd /d "%~dp0"
call :verify > "%~dp0dogrulama.log" 2>&1
type "%~dp0dogrulama.log"
pause
exit /b

:verify
docker compose --profile web ps -a
docker compose -f compose.test.yaml ps -a
curl.exe --max-time 5 -fsS http://127.0.0.1:5173/api/v1/health/ready
if errorlevel 1 (
  docker compose --profile web up -d --build --wait --wait-timeout 150
  if errorlevel 1 docker compose --profile web logs --tail 20 api migrate frontend
)
curl.exe --max-time 5 -fsS http://127.0.0.1:5173/api/v1/auth/session
docker compose -f compose.test.yaml up -d --wait --wait-timeout 60
if errorlevel 1 exit /b 1
set "TEST_DATABASE_URL=postgresql://sales_forecasting_test:local-test-only@127.0.0.1:55432/sales_forecasting_test"
cd backend
.venv\Scripts\python.exe -m pytest -q --tb=short
cd ..\frontend
set "PLAYWRIGHT_CHANNEL=chrome"
set "PLAYWRIGHT_BASE_URL=http://127.0.0.1:5173"
call node_modules\.bin\playwright.cmd test tests/lab-live.spec.ts --reporter=line
exit /b %errorlevel%
