"""Private controller configuration. No credentials in UI, snapshot or model environment."""
import os
import stat,json,time
import re
from pathlib import Path

def enabled():
    return os.getenv('SPRITE_ADMIN_ONLY')=='yes' and os.getenv('ENABLE_FLY')=='yes'

def credentials():
    if not (enabled() and os.getenv('FLY_WORKER_POOL')=='qr' and
            os.getenv('SPRITE_CONNECTOR')=='parallax-public' and
            re.fullmatch(r'studio--parallax-control--[a-z0-9-]+\.sprites\.app',os.getenv('PUBLIC_HOST',''))
            and not any(os.getenv(x) for x in ('PARALLAX_USERS','FLY_API_TOKEN','FLY_ACCESS_TOKEN','SPRITE_TOKEN'))
            and os.getenv('FLY_ORG') and os.getenv('GITHUB_ALLOWLIST')
            and 1<=int(os.getenv('MAX_TOTAL_JOBS','0'))<=12
            and 3<=int(os.getenv('MAX_SPRITES','0'))<=8):
        raise ValueError('Private pool configuration incomplete')
    path=Path(os.environ.get('POOL_TOKEN_FILE',''))
    if not path.is_absolute() or path.is_symlink() or not path.is_file():
        raise ValueError('Expected a private token file')
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)) as handle:
        meta=os.fstat(handle.fileno())
        if (not stat.S_ISREG(meta.st_mode) or meta.st_uid!=os.getuid()
                or stat.S_IMODE(meta.st_mode)!=0o600 or meta.st_size>16384):
            raise ValueError('Token must be owner-only')
        token=handle.read(16385).strip()
    if token.startswith('{'):
        grant=json.loads(token)
        if (not isinstance(grant,dict) or type(grant.get('expires')) is not int
                or not 60 < grant['expires']-time.time() <= 900):
            raise ValueError('Renew the short-lived worker grant')
        token=grant.get('token')
    elif os.getenv('PRIVATE_POOL')=='yes':
        raise ValueError('Use an expiring worker grant')
    if not isinstance(token,str):raise ValueError('Invalid grant format')
    if not token or any(ch.isspace() for ch in token):raise ValueError('Missing worker grant')
    return token
