' run_hidden.vbs - uruchamia run_pipeline_scheduled.bat bez okna konsoli (dla Harmonogramu zadan).
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = dir
WScript.Quit sh.Run("cmd /c """"" & dir & "\run_pipeline_scheduled.bat""""", 0, True)
