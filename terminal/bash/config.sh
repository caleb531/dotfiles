#!/usr/bin/env bash
# config.sh
# Caleb Evans

# Expand multiple subdirectories using the globstar (**) option
shopt -s globstar 2> /dev/null
# Enable extended glob syntax (like [!])
shopt -s extglob 2> /dev/null
# Ensure that command history is appended to and not overwritten
shopt -s histappend 2> /dev/null

# Navigate command history matching typed input using up/down arrow keys
bind '"\e[A": history-search-backward' 2> /dev/null
bind '"\e[B": history-search-forward' 2> /dev/null
# Automatically add trailing slash to autocompleted directory symlinks
bind 'set mark-symlinked-directories on' 2> /dev/null
# Make autocompletion case-insensitive
bind 'set completion-ignore-case on' 2> /dev/null

# If shell is Bash 4 or newer
if [ "${BASH_VERSINFO[0]}" -ge 4 ]; then

	# If Bash Completion is installed, load completions
	if [ -f "$BREW_PREFIX"/etc/profile.d/bash_completion.sh ]; then
		# Re-enable v1 completions
		export BASH_COMPLETION_COMPAT_DIR="$BREW_PREFIX/etc/bash_completion.d"
		source "$BREW_PREFIX"/etc/profile.d/bash_completion.sh
	fi

fi

# Load fnm (a significantly-faster alternative to nvm) for managing multiple
# Node versions
source ~/dotfiles/terminal/bash/load_fnm.sh

# Added by OrbStack: command-line tools and integration
source ~/.orbstack/shell/init.bash 2>/dev/null || :

# tabtab source for packages (used by pnpm)
# uninstall by removing these lines
if [ -f ~/.config/tabtab/bash/__tabtab.bash ]; then
	source ~/.config/tabtab/bash/__tabtab.bash
fi
