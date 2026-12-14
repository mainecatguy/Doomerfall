# UZDoom crashes loading saves made inside many main quest dungeons

Priority: high
Feature: Saving and loading
From: queue/questbot/done/03.opus.haiku-plays-main-quest-dungeons.md
Closed: 2026-12-14, Fixed in 8adbda98, merged in e44a0356 (work/notes/20261214-savecrash.md)

9 of 18 saves made by tools/mainquest/dungeon_saves.py (mq04 Scourg Barrow, mq08 Castle Daggerfall, mq11/mq18/mq20 Orsinium, mq17/mq501 Castle Wayrest, mq21/mq500 Castle Sentinel) crash UZDoom during -loadgame. Console: '[bridge] load 1: bundle checked ... Doom frozen', then 'Found Player's (0) data', then crash. Launcher: 'UZDoom exited first with code 1000'. CrashReport.zip shows C0000005, null read at uzdoom.exe+0x581BE1 (same offset every report; +0x581BD1 in the questbotb build); dumps in D:\dev\DoomDaggerfall-loop\review\questbot-mq\session3\run\CrashReport.zip and session4. Other dungeons load fine. Function not identified. Could break players who save in these dungeons and load. Confidence: high it reproduces with these saves; medium in a normal game (saves made with -dfmainquestkeep, god mode, power). Source 20261214-034839-r2-questbot.
