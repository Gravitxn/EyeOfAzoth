#!/usr/bin/env bash
# Builds the four Windows programs with Mono's C# compiler (targets .NET Framework 4.8,
# which every Windows 10/11 PC already has). Works on Linux (CI) or anywhere with mono-devel.
set -euo pipefail
cd "$(dirname "$0")"
OUT=dist
mkdir -p "$OUT"
S=src/EyeOfAzoth
REFS="-r:System.dll -r:System.Core.dll -r:Microsoft.CSharp.dll"
mcs -sdk:4.8 -target:winexe -optimize+ -win32icon:$S/azoth.ico -out:$OUT/EyeOfAzoth.exe $REFS \
    -r:System.Drawing.dll -r:System.Windows.Forms.dll \
    $S/AppInfo.cs $S/Native.cs $S/Device.cs $S/Shared.cs $S/Scheduler.cs $S/PixelFontData.cs $S/PixelUi.cs $S/Gui.cs
mcs -sdk:4.8 -target:winexe -optimize+ -win32icon:$S/azoth.ico -define:AGENT -out:$OUT/EyeOfAzothAgent.exe $REFS \
    $S/AppInfo.cs $S/Native.cs $S/Device.cs $S/Shared.cs $S/Agent.cs
mcs -sdk:4.8 -target:exe -optimize+ -define:CONSOLE -out:$OUT/EyeOfAzothConsole.exe $REFS \
    $S/AppInfo.cs $S/Native.cs $S/Device.cs $S/Shared.cs $S/Scheduler.cs $S/Program.cs
mcs -sdk:4.8 -target:exe -optimize+ -define:CHECK -out:$OUT/AzothCheck.exe -r:System.dll $S/AppInfo.cs tools/AzothCheck/AzothCheck.cs
echo "Built: $(ls $OUT/*.exe | tr '\n' ' ')"
