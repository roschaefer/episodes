function fish_prompt; printf '$ '; end
function fish_right_prompt; end
set -g fish_greeting
set -g fish_color_normal 081421
set -g fish_color_command 0a6b9c
set -g fish_color_param 081421
set -g fish_color_option 7950a3
set -g fish_color_quote 247044
set -g fish_color_error b3261e
set -g fish_color_autosuggestion 5d7189
function git
    command git $argv 2>&1 | string replace --all -- "$COMPARISON" '$COMPARISON'
end
