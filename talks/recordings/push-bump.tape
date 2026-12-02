Output talks/recordings/push-bump.mp4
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
Type@1ms `bash talks/recordings/docs-shell.sh git-splice/docs/tests/walkthrough/scrut-setup.sh`
Enter
Wait
Type@1ms `git splice pull vendor/pkg-a >/dev/null`
Enter
Wait
Type@1ms `echo "a local fix" >>vendor/pkg-a/file.txt && git commit -qam "pkg-a: a local fix"`
Enter
Wait
Type@1ms `git splice push vendor/pkg-a`
Enter
Wait
Type@1ms `echo "a parser fix" >>vendor/pkg-a/file.txt && git commit -qam "pkg-a: fix INTERNAL-123"`
Enter
Wait
Type@1ms `export rebuilt=$(git splice rebuild vendor/pkg-a)`
Enter
Wait
Type@1ms `git worktree add -q --detach ../edited $rebuilt`
Enter
Wait
Type@1ms `cd ../edited`
Enter
Wait
Type@1ms `git commit -q --amend -m "pkg-a: fix the parser"`
Enter
Wait
Type@1ms `export edited=$(git rev-parse HEAD)`
Enter
Wait
Type@1ms `cd ../monorepo`
Enter
Wait
Type@1ms `git splice log vendor/pkg-a`
Enter
Wait
Type@1ms `git splice push --rebuilt-commit $edited vendor/pkg-a`
Enter
Wait
Type@1ms `git splice log vendor/pkg-a`
Enter
Wait
Type@1ms `clear`
Enter
Wait
Show
Sleep 1s
Type `git splice pull --bump vendor/pkg-a`
Enter
Wait
Sleep 2s
Type `git worktree remove ../edited`
Enter
Wait
Sleep 2s
Sleep 2s
