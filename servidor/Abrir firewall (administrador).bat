@echo off
rem El script pide permisos de administrador (Windows mostrara su ventana).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0abrir_firewall.ps1"
