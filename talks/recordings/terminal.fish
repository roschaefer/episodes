function fish_prompt; printf '$ '; end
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
# an empty pattern replaces nothing.
function git
    if test -z "$COMPARISON$UPSTREAM"
        command git $argv 2>&1
        return
    end
    command git $argv 2>&1 | string replace --all -- "$COMPARISON" '$COMPARISON' | string replace --all -- "$UPSTREAM" '$UPSTREAM'
    # git's status, not string replace's, which fails when nothing matched,
    # so that && after a quiet command goes on.
    return $pipestatus[1]
end
