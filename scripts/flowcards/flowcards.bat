@echo off
rem Opens FlowCards on this checkout in its own window; closing the window stops it. The shortcut that
rem make_shortcut.py makes does the same with no console window at all. FlowCards lives in D:\dev\FlowCards;
rem set FLOWCARDS to use another copy.
start "" pythonw "%~dp0open_flowcards.pyw"
