Output talks/recordings/01-git-submodule-e2dfa186.mp4
Set Shell bash
Set FontFamily "DejaVu Sans Mono"
Set FontSize 38
Set LineHeight 1.25
Set TypingSpeed 45ms
Set CursorBlink false
Set Theme {"background":"#ffffff","foreground":"#081421","cursor":"#0a6b9c","selection":"#dcebf5","black":"#081421","red":"#b3261e","green":"#247044","yellow":"#805d00","blue":"#0a6b9c","magenta":"#7950a3","cyan":"#006d77","white":"#f0f3f5","brightBlack":"#5d7189","brightRed":"#b3261e","brightGreen":"#247044","brightYellow":"#805d00","brightBlue":"#0a6b9c","brightMagenta":"#7950a3","brightCyan":"#006d77","brightWhite":"#ffffff"}
Set WaitPattern /^\$ ?$/
Set WaitTimeout 120s
Set Width 1756
Set Height 696
Set Padding 40
Hide
Type@1ms `bash talks/recordings/docs-shell.sh git-splice/docs/05-comparisons/01-git/01-git-submodule.md media/recordings/01-git-submodule-e2dfa186/prepare.sh`
Enter
Wait
Type@1ms `clear`
Enter
Wait
Show
Sleep 1s
Type `git log --oneline -- vendor/lib/src/parse.txt`
Enter
Wait
Sleep 2s
Type `git -C vendor/lib log --oneline -1 -- src/parse.txt`
Enter
Wait
Sleep 2s
Type `git grep -c line`
Enter
Wait
Sleep 2s
Type `git grep --recurse-submodules -c line`
Enter
Wait
Sleep 2s
Type `git blame vendor/lib/src/parse.txt`
Enter
Wait
Sleep 2s
Sleep 2s
