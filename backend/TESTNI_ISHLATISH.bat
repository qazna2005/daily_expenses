@echo off
chcp 65001 > nul
title Daily Expenses - Testlarni Tekshirish
color 0a
echo ====================================================================
echo          DAILY_EXPENSES — BARCHA TESTLARNI TEKSHIRISH
echo ====================================================================
echo.
cd /d D:\backend
py test_system.py
echo.
echo ====================================================================
echo Sinov yakunlandi! Natijani tepada ko'rishingiz mumkin.
echo ====================================================================
pause
