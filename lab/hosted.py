"""Private controller configuration. No credentials in UI, snapshot or model environment."""
import os
import stat
import re
from pathlib import Path

def enabled():
    return os.getenv('SPRITE_ADMIN_ONLY')=='yes' and os.getenv('ENABLE_FLY')=='yes'

def credentials():
    if not (enabled() and os.getenv('FLY_WORKER_POOL')=='qr' and
            os.getenv('SPRITE_CONNECTOR')=='parallax-public' and
            re.fullmatch(r'studio--parallax-control--[a-z0-9-]+\.sprites\.app',os.getenv('PUBLIC_HOST',''))
            and not any(os.getenv(x) for x in ('PARALLAX_USERS','FLY_API_TOKEN','SPRITE_TOKEN'))
            and os.getenv('FLY_ORG') and os.getenv('GITHUB_ALLOWLIST')
            and 1<=int(os.getenv('MAX_TOTAL_JOBS','0'))<=12
            and 3<=int(os.getenv('MAX_SPRITES','0'))<=8):
        raise ValueError('Private pool configuration incomplete')
    path=Path(os.environ.get('POOL_TOKEN_FILE',''))
    if not path.is_absolute() or path.is_symlink() or not path.is_file():
        raise ValueError('Expected a private token file')
    meta=path.stat()
    if meta.st_uid!=os.getuid() or stat.S_IMODE(meta.st_mode)!=0o600 or meta.st_size>16384:
        raise ValueError('Token must be owner-only')
    token=path.read_text().strip()
    if not token or any(ch.isspace() for ch in token):raise ValueError('Missing worker grant')
    return token
