Output talks/recordings/submodule-status.mp4
Set Shell bash
Set FontFamily "DejaVu Sans Mono"
Set FontSize 48
Set Width 1920
Set Height 1080
Set Padding 40
Set TypingSpeed 45ms
Set Theme {"background":"#ffffff","foreground":"#081421","cursor":"#0a6b9c","selection":"#dcebf5","black":"#081421","red":"#b3261e","green":"#247044","yellow":"#805d00","blue":"#0a6b9c","magenta":"#7950a3","cyan":"#006d77","white":"#f0f3f5","brightBlack":"#5d7189","brightRed":"#b3261e","brightGreen":"#247044","brightYellow":"#805d00","brightBlue":"#0a6b9c","brightMagenta":"#7950a3","brightCyan":"#006d77","brightWhite":"#ffffff"}
Set WaitPattern /^\$ ?$/
Set WaitTimeout 120s
Hide
Type@1ms `bash talks/recordings/comparison-shell.sh`
Enter
Wait
Type@1ms `git submodule add -q \`
Enter
Type@1ms `  https://git.example.com/lib.git vendor/lib`
Enter
Wait
Type@1ms `git commit -q -m "add lib as a submodule"`
Enter
Wait
Type@1ms `git ls-tree --abbrev=7 HEAD vendor/lib`
Enter
Wait
Type@1ms `cat .gitmodules`
Enter
Wait
Type@1ms `clear`
Enter
Wait
Show
Sleep 1s
Type `echo "fix" >>vendor/lib/src/parse.txt`
Enter
Wait
Sleep 2s
Type `echo "call parse()" >>app/main.txt`
Enter
Wait
Sleep 2s
Type `git status --short`
Enter
Wait
Sleep 2s
Sleep 2s
