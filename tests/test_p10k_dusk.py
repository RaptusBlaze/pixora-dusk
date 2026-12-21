"""Exercise the actual Powerlevel10k expansion without a VPN or NetworkManager."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("zsh"), "requires Zsh")
class DuskPromptTest(unittest.TestCase):
    def test_proton_cache_including_empty_results(self):
        profile = Path(__file__).resolve().parents[1] / "extras/zsh/p10k-dusk.zsh"
        script = """
            source "$1"
            exec 3>&2
            nmcli() {
                print -u3 query
                print 'Other network'
                [[ -n $server ]] && print -r -- "ProtonVPN $server"
            }
            render() { print -r -- "code=${(e)POWERLEVEL9K_VPN_IP_CONTENT_EXPANSION}" }
            server='CH#42'
            render
            server='DE#12'
            render
            (( SECONDS += 5 ))
            render
            server=''
            (( SECONDS += 5 ))
            render
            render
        """
        result = subprocess.run(["zsh", "-f", "-c", script, "test", str(profile)],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.splitlines(),
                         ["code=CH#42", "code=CH#42", "code=DE#12", "code=", "code="])
        self.assertEqual(result.stderr.splitlines(), ["query"] * 3)
