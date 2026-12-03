Output talks/recordings/submodule-worktree-shared.mp4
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
Type@1ms `bash talks/recordings/docs-shell.sh git-splice/docs/05-comparisons/01-git/01-git-submodule.md`
Enter
Wait
Type@1ms `git submodule add \`
Enter
Type@1ms `  https://git.example.com/lib.git vendor/lib`
Enter
Wait
Type@1ms `git commit -m "add lib as a submodule"`
Enter
Wait
Type@1ms `echo "fix" >>vendor/lib/src/parse.txt`
Enter
Wait
Type@1ms `echo "call parse()" >>app/main.txt`
Enter
Wait
Type@1ms `git status --short`
Enter
Wait
Type@1ms `git -C vendor/lib commit -q -a -m "fix parse()" &&`
Enter
Type@1ms `  git commit -q -a -m "app: call parse()"`
Enter
Wait
Type@1ms `git init -q --bare ../origin.git && git push -q ../origin.git main`
Enter
Wait
Type@1ms `git clone -q --recurse-submodules ../origin.git ../colleague`
Enter
Wait
Type@1ms `git -C vendor/lib push -q &&`
Enter
Type@1ms `  rm -rf ../colleague &&`
Enter
Type@1ms `  git clone -q --recurse-submodules ../origin.git ../colleague &&`
Enter
Type@1ms `  echo cloned`
Enter
Wait
Type@1ms `git worktree add -q ../feature -b feature && ls -A ../feature/vendor/lib`
Enter
Wait
Type@1ms `cd ../feature && git submodule status`
Enter
Wait
Type@1ms `git submodule update -q --init && cat vendor/lib/.git`
Enter
Wait
Type@1ms `clear`
Enter
Wait
Show
Sleep 1s
Type `cd ../feature &&`
Enter
Type `  git config submodule.vendor/lib.url \`
Enter
Type `  https://git.example.com/lib-fork.git`
Enter
Wait
Sleep 2s
Type `cd ../monorepo && git config submodule.vendor/lib.url`
Enter
Wait
Sleep 2s
Type `git worktree remove ../feature`
Enter
Wait
Sleep 2s
Sleep 2s
