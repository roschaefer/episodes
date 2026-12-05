Output talks/recordings/failed-push-below-16f51733-beside.mp4
Set Shell bash
Set FontFamily "DejaVu Sans Mono"
Set FontSize 26
Set LineHeight 1.25
Set TypingSpeed 45ms
Set CursorBlink false
Set Theme {"background":"#ffffff","foreground":"#081421","cursor":"#0a6b9c","selection":"#dcebf5","black":"#081421","red":"#b3261e","green":"#247044","yellow":"#805d00","blue":"#0a6b9c","magenta":"#7950a3","cyan":"#006d77","white":"#f0f3f5","brightBlack":"#5d7189","brightRed":"#b3261e","brightGreen":"#247044","brightYellow":"#805d00","brightBlue":"#0a6b9c","brightMagenta":"#7950a3","brightCyan":"#006d77","brightWhite":"#ffffff"}
Set WaitPattern /^\$ ?$/
Set WaitTimeout 120s
Set Width 844
Set Height 696
Set Padding 40
Hide
Type@1ms `bash talks/recordings/docs-shell.sh git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/failed-push-below.md media/recordings/failed-push-below-16f51733/prepare.sh`
Enter
Wait
Type@1ms `clear`
Enter
Wait
Show
Sleep 1s
Type `echo "c in the monorepo" >>vendor/a/b/c/file.txt &&`
Enter
Type `  git commit -q -am "m1: c in the monorepo"`
Enter
Wait
Sleep 2s
Sleep 2s
