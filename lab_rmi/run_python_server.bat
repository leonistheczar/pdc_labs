@echo off

cd /d "%~dp0"

echo Starting Python RMI server (registry 1099 + MultiplyServer)...

py lab_rmi.py server

