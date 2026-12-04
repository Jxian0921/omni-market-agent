Set WshShell = CreateObject("WScript.Shell")
strDir = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = strDir
WshShell.Run "pythonw agent.py --listen-telegram", 0, False
MsgBox "Omni-Market 24/7 Sentinel is now running silently in the background on your PC!", 64, "AmuroStockAgent Started"
