#!/usr/bin/env bash

echo "Configuring Codex..."

# Locate Codex user configuration while respecting a custom Codex home
codex_config_dir="${CODEX_HOME:-"$HOME/.codex"}"

# Stop with a useful message when the TOML editor has not been installed yet
if ! type yq &> /dev/null; then
	>&2 echo 'yq must be installed before running this script'
	exit 1
fi

# Stop if Codex directory does not exist (although it should because it should
# already be installed at this point)
if [ ! -d "$codex_config_dir" ]; then
	>&2 echo "Codex directory does not exist: $codex_config_dir"
	exit 1
fi

# Because Codex CLI's config.toml mixes configuration with machine-specific
# trust policies and other state, it's not very maintainable to symlink it into
# the dotfiles; however, we can still keep the configuration we care about most,
# then ensure they get merged into the local config.toml
yq eval-all \
	--input-format toml \
	--output-format toml \
	--inplace \
	'select(fileIndex == 0) * select(fileIndex == 1)' \
	"$codex_config_dir"/config.toml \
	~/dotfiles/codex/config.toml || exit $?

# Link the whole directory because Codex skips symlinked rule files
rm -rf "$codex_config_dir"/rules || exit $?
ln -s ~/dotfiles/codex/rules "$codex_config_dir"/rules || exit $?
# Link setup-managed approvals so repository changes apply immediately
ln -sf ~/dotfiles/codex/AGENTS.md "$codex_config_dir"/AGENTS.md || exit $?

codex_skills_dir="$codex_config_dir/skills"
if ! mkdir -p "$codex_skills_dir"; then
	exit 1
fi

# Link each skill alongside Codex's built-in and independently installed skills
for skill_dir in "$HOME/dotfiles/codex/skills"/*; do
	skill_link="$codex_skills_dir/${skill_dir##*/}"
	# Skip non-directories and links that already resolve to this skill
	if [[ ! -d "$skill_dir" || "$skill_link" -ef "$skill_dir" ]]; then
		continue
	fi
	# Pass the parent directory so ln uses the source name and reports a
	# collision if that name is already taken
	if ! ln -s "$skill_dir" "$codex_skills_dir/"; then
		continue
	fi
done
