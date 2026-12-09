# In a linked worktree, e.g. one a command checked out beside the
# repository, the prompt names its folder; elsewhere it's a bare "$ ".
function fish_prompt
    set -l git_dir (command git rev-parse --path-format=absolute --git-dir 2>/dev/null)
    set -l common_dir (command git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
    test -n "$git_dir" -a "$git_dir" != "$common_dir"; and printf '[%s] ' (path basename $PWD)
    printf '$ '
end
function fish_right_prompt; end
set -g fish_greeting
set -g fish_color_normal 081421
set -g fish_color_command 0a6b9c
set -g fish_color_param 081421
set -g fish_color_option 7950a3
set -g fish_color_quote 247044
# Typed commands appear as on a slide: no suggestions, and no red while
# a command name is still incomplete.
set -g fish_autosuggestion_enabled 0
set -g fish_color_error 081421
# Paths the docs show by their variable's name, as their setup's git does;
# an empty pattern replaces nothing. scrut runs git without a terminal,
# where git log names no refs after a commit, so the recording doesn't either.
function git
    if test -z "$COMPARISON$UPSTREAM"
        command git -c log.decorate=no $argv 2>&1
        return
    end
    command git -c log.decorate=no $argv 2>&1 | string replace --all -- "$COMPARISON" '$COMPARISON' | string replace --all -- "$UPSTREAM" '$UPSTREAM'
    # git's status, not string replace's, which fails when nothing matched,
    # so that && after a quiet command goes on.
    return $pipestatus[1]
end
# The docs set a variable as bash does, NAME=$(command), which fish can't
# parse: Enter runs such a line as fish's set -gx and leaves it on screen
# as typed; any other line runs as usual.
function recording_execute
    set -l line (commandline)
    if string match -qr '^(?<name>[A-Za-z_][A-Za-z0-9_]*)=(?<value>.*)$' -- "$line"
        echo
        eval "set -gx $name $value"
        commandline -r ''
        commandline -f repaint
    else
        commandline -f execute
    end
end
bind enter recording_execute
