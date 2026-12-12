"""The "Move to Wrennie" page and what runs behind it, as far as it can be checked without a station:
nothing unsigned from the internet is ever run, only the station's owner may ask, and the page is
reached the way the other owner's pages are."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOVER = (ROOT / "scripts" / "wrennie_move.sh").read_text(encoding="utf-8")
API = (ROOT / "scripts" / "wrennie_api.php").read_text(encoding="utf-8")
PAGE = (ROOT / "scripts" / "wrennie.php").read_text(encoding="utf-8")
SCRIPT = (ROOT / "homepage" / "static" / "wrennie.js").read_text(encoding="utf-8")
VIEWS = (ROOT / "homepage" / "views.php").read_text(encoding="utf-8")
COMMON = (ROOT / "scripts" / "common.php").read_text(encoding="utf-8")
RELEASES = (ROOT / "scripts" / "release_updates.php").read_text(encoding="utf-8")


def test_nothing_unsigned_from_the_internet_is_run():
    obtain = MOVER[MOVER.index("obtain() {") : MOVER.index("keep_log() {")]
    downloads = obtain[obtain.index("if [[ ! -f $SIGNERS ]]; then") :]
    # Without the key there is no download at all; with it, each file is checked before it is used.
    assert "fetch " not in obtain[: obtain.index("if [[ ! -f $SIGNERS ]]; then")]
    assert downloads.index("CODE=unsigned") < downloads.index("fetch 30")
    assert downloads.index('if ! signed "$INSTALLER"; then') < downloads.index("[[ $want == all ]] || return 0")
    assert downloads.count('if ! signed "$BUNDLE"; then') == 1
    # Only https, only GitHub's own addresses, and the installer is never piped from the network.
    assert "--proto '=https' --proto-redir '=https'" in MOVER and 'startswith("https://github.com/")' in MOVER
    assert not re.search(r"curl[^\n]*\|\s*(sudo\s+)?bash", MOVER)
    # A rehearsal's folder is named only by a file of root's own.
    assert '[[ -f $CONF && ! -L $CONF && "$(stat -c %u "$CONF")" == 0 ]]' in MOVER


def test_the_installer_is_the_one_judge():
    assert 'bash "$INSTALLER" --check' in MOVER and '--progress "$STATE/status.json"' in MOVER
    assert "--share-disk" in MOVER and "SHARE=1" in MOVER  # only when its owner ticked the box
    for decides in ("MemTotal", "df -", "arecord", "systemctl stop", "systemctl mask"):
        assert decides not in MOVER, decides
    # The setup code is the page's to hand over: never in the log, never on a command line.
    assert 'WRENNIE_SETUP_CODE="$SETUP_CODE" bash' in MOVER and 'grep --line-buffered -v "setup code"' in MOVER


def test_only_the_owner_may_ask_and_only_from_the_stations_own_pages():
    guard = API.index("if (!is_authenticated()) wrennie_json(['error' => 'auth'], 403);")
    header = API.index("HTTP_X_REQUESTED_WITH")
    assert guard < header < API.index("exec(", header)
    assert API.count("exec(") == 3 and "shell_exec" not in API and "WWW-Authenticate" not in API
    assert "$action === 'start' && $method === 'POST'" in API
    assert re.search(r"if\(\$_GET\['view'\] == \"Wrennie\"\)\{\s*ensure_authenticated\(\);", VIEWS)
    assert "'Wrennie'" in COMMON[COMMON.index("function is_protected_view") : COMMON.index("function ensure_authenticated")]


def test_the_page_says_what_matters_before_the_button():
    for said in (
        "Still BirdNET, in its newer version.",
        "the BirdNET model V3.0",
        "Enhanced is stopped, never removed.",
        "If it hears nothing, Enhanced is started again as it was.",
        "Going back is in Wrennie&rsquo;s Settings, under Advanced.",
        "Nothing changes until you press the button.",
    ):
        assert said in PAGE, said
    assert "Only the sound goes: every detection stays in your history." in SCRIPT
    assert "disabled = !found || !found.can || (found.share && !shareOk.checked)" in SCRIPT
    # The steps shown are the installer's own, in its order.
    assert re.findall(r'data-step="(\w+)"', PAGE) == ["download", "install", "history", "model", "start", "takeover"]


def test_the_notice_can_be_put_away_and_is_never_on_the_page_itself():
    notice = VIEWS[VIEWS.index("/* Wrennie, the next version") : VIEWS.index("function update_species_list")]
    assert "SILENCE_UPDATE_INDICATOR" in notice and "['Wrennie', 'Kiosk']" in notice
    assert 'href="?view=Wrennie"' in notice and 'id="wrennieNoticeLater"' in notice
    assert "wrennie-notice-until" in notice and "putNoticeAway(30)" in SCRIPT


def test_the_release_check_follows_a_renamed_repository():
    assert "--location --proto-redir =https --max-redirs 3" in RELEASES and "--proto =https" in RELEASES
