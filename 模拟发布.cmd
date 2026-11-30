@echo off
cd /d "%~dp0"
echo Open http://127.0.0.1:8084/ in your browser.
python -m http.server 8084 --bind 127.0.0.1 --directory dist
