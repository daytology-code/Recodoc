@echo off
chcp 65001 >nul
echo ========================================================
echo   Recodoc — 로컬 AI (Ollama + Qwen 3.5 4B) 자동 설치
echo ========================================================
echo.

set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"

if not exist "%OLLAMA_EXE%" (
    echo [1/3] Ollama 다운로드 중...
    curl.exe -L --retry 3 -o "%TEMP%\OllamaSetup.exe" "https://ollama.com/download/OllamaSetup.exe"
    if errorlevel 1 (
        echo [오류] Ollama 다운로드에 실패했습니다. 인터넷 연결을 확인해 주세요.
        pause
        exit /b 1
    )
    echo [2/3] Ollama 설치 중... (잠시만 기다려 주세요)
    "%TEMP%\OllamaSetup.exe" /VERYSILENT /NORESTART
    del /q "%TEMP%\OllamaSetup.exe" >nul 2>&1
) else (
    echo [1/3] Ollama가 이미 설치되어 있습니다.
)

echo [3/3] 상업 사용 안전 로컬 요약 모델 (qwen3.5:4b, Apache-2.0, 약 2.8GB) 다운로드 중...
start "" /B "%OLLAMA_EXE%" serve >nul 2>&1
timeout /t 3 /nobreak >nul
"%OLLAMA_EXE%" pull qwen3.5:4b

echo.
echo ========================================================
echo   로컬 AI 준비가 완료되었습니다! 이제 Recodoc을 실행하세요.
echo   (PC 사양에 따라 앱 내 「AI 요약 · 모델」 탭에서 2B/9B/Gemma 4를 선택할 수 있습니다.)
echo ========================================================
pause
