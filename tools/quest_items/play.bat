rem Quest items demo. You start in The Woodwing Residence. About 8 seconds in, the shipped quest O0B10Y05 starts with
rem its house moved here: its painting appears at the house's quest item marker. Look at it and press E to take it.
rem A few seconds later the test clicks the quest giver for you, and the reward message appears.
rem Leave the house and come back: the painting stays gone.
@echo off
cd /d "%~dp0"
if not exist run\saves mkdir run\saves
copy /y play\save18.zds run\saves\start.zds >nul
set G=D:\dev\DoomDaggerfall\GameResources
set M=D:\dev\DoomDaggerfall\GameMods
start "" doomerfall-launcher.exe --uzdoom "%~dp0uzdoom\uzdoom.exe" --dfu "%~dp0dfu\DaggerfallUnity.exe" --iwad "%G%\wads\DOOM2.WAD" --uzdoom-cwd "%~dp0run" --log "%~dp0run\play-launcher.log" ^
 --mod "%M%\DoomRL_Arsenal_1.1.5.pk3" --mod "%M%\DoomRL_Monsters_Beta_7.3.pk3" --mod "%M%\drlax_1.2b.pk3" ^
 --mod "%~dp0data\ddruntime.pk3" --mod "%~dp0data\overworld.pk3" --mod "%~dp0data\privateershold.wad" --mod "%~dp0data\privateershold_mesh.pk3" --mod "%~dp0data\privateershold_doors.pk3" ^
 --mod "%~dp0dfitems.pk3" --mod "%~dp0doomerfall.pk3" --mod "%~dp0doomerfall-drla.pk3" ^
 --uzdoom-arg -dfflow --uzdoom-arg -config --uzdoom-arg "%~dp0run\play.ini" --uzdoom-arg -savedir --uzdoom-arg "%~dp0run\saves" ^
 --uzdoom-arg -dfbridgelog --uzdoom-arg "%~dp0run\play-uz.log" --uzdoom-arg -ddtowncache --uzdoom-arg "%~dp0data\cache" ^
 --uzdoom-arg -ddconverter --uzdoom-arg "%~dp0data\converter\DungeonConverter.exe" --uzdoom-arg -ddarena2 --uzdoom-arg "%G%\DAGGER\ARENA2" ^
 --uzdoom-arg +vid_fullscreen --uzdoom-arg 0 --uzdoom-arg -loadgame --uzdoom-arg start.zds ^
 --dfu-arg -dfflow --dfu-arg "%G%\DAGGER" --dfu-arg -dfbridgelog --dfu-arg "%~dp0run\play-df.log" --dfu-arg -screen-fullscreen --dfu-arg 0 ^
 --dfu-arg -dfquestitemtest --dfu-arg O0B10Y05:_townhouse_ --dfu-arg -dfquestitemturnin --dfu-arg -dfquestitemdemo
