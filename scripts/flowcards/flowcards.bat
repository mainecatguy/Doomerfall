@echo off
rem Opens FlowCards on this checkout. FlowCards lives in D:\dev\FlowCards once the owner moves it there; until then it is
rem the copy the build run left in the review folder. Set FLOWCARDS to use another copy.
setlocal
set "PROJECT=%~dp0..\.."
if not defined FLOWCARDS if exist "D:\dev\FlowCards\flowcards.py" set "FLOWCARDS=D:\dev\FlowCards"
if not defined FLOWCARDS set "FLOWCARDS=D:\dev\DoomDaggerfall-loop\review\20261214-flowcards\FlowCards"
python "%FLOWCARDS%\flowcards.py" --project "%PROJECT%"
