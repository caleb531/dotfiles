#!/usr/bin/env bash

echo "Configuring all..."

~/dotfiles/setup/create_symlinks.sh
~/dotfiles/setup/setup_prefs.sh
~/dotfiles/setup/install_brew.sh
~/dotfiles/setup/install_casks.sh
~/dotfiles/setup/install_packages.sh
~/dotfiles/setup/setup_codex.sh
~/dotfiles/setup/setup_claude.py
~/dotfiles/setup/install_mas_apps.sh
~/dotfiles/setup/set_default_apps.sh
~/dotfiles/setup/setup_tm.sh
