Output talks/recordings/subtree-rejoin.mp4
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
Type@1ms `bash talks/recordings/docs-shell.sh git-splice/docs/05-comparisons/01-git/02-git-subtree.md`
Enter
Wait
Type@1ms `git rev-list --count HEAD`
Enter
Wait
Type@1ms `git subtree add --squash --prefix=vendor/lib \`
Enter
Type@1ms `  https://git.example.com/lib.git main`
Enter
Wait
Type@1ms `git rev-list --count HEAD`
Enter
Wait
Type@1ms `echo "app commit 41" >>app/main.txt && git commit -q -a -m "app commit 41" &&`
Enter
Type@1ms `  echo "lib fix 1" >>vendor/lib/src/parse.txt && git commit -q -a -m "lib fix 1" &&`
Enter
Type@1ms `  echo "app commit 42" >>app/main.txt && git commit -q -a -m "app commit 42" &&`
Enter
Type@1ms `  echo "lib fix 2" >>vendor/lib/src/parse.txt && git commit -q -a -m "lib fix 2"`
Enter
Wait
Type@1ms `clear`
Enter
Wait
Show
Sleep 1s
Type `git subtree split --rejoin --squash --prefix=vendor/lib`
Enter
Wait
Sleep 2s
Type `git log -1 --format=%b`
Enter
Wait
Sleep 2s
Type `git log --oneline -1 HEAD^`
Enter
Wait
Sleep 2s
Sleep 2s
