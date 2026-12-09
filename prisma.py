"""Prisma Trainers: launcher leve dos trainers do Fling, com botões de cheat (estilo Wand)."""
import base64, codecs, ctypes, json, mimetypes, os, re, sys, time, uuid
from pathlib import Path

CONGELADO = getattr(sys, "frozen", False)  # rodando como .exe (PyInstaller)
PASTA = Path(sys.executable).parent if CONGELADO else Path(__file__).resolve().parent  # dados: ao lado do .exe
RECURSOS = Path(getattr(sys, "_MEIPASS", PASTA))  # interface, logo e ícone: dentro do pacote
sys.path.insert(0, str(PASTA / "libs"))  # bibliotecas próprias: abre igual como usuário ou administrador
BIBLIOTECA = PASTA / "biblioteca.json"
PASTA_TRAINERS = r"D:\Games"

# ---------- teclas ----------
VK = {"ctrl": 0x11, "control": 0x11, "alt": 0x12, "shift": 0x10,
      "space": 0x20, "espaco": 0x20, "enter": 0x0D, "tab": 0x09, "esc": 0x1B,
      "backspace": 0x08, "insert": 0x2D, "ins": 0x2D, "delete": 0x2E, "del": 0x2E,
      "home": 0x24, "end": 0x23, "pageup": 0x21, "pgup": 0x21, "pagedown": 0x22, "pgdn": 0x22,
      "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27, "~": 0xC0, "`": 0xC0,
      "num+": 0x6B, "num-": 0x6D, "num*": 0x6A, "num/": 0x6F, "num.": 0x6E}
VK.update({f"f{n}": 0x6F + n for n in range(1, 25)})
VK.update({f"num{n}": 0x60 + n for n in range(10)})
VK.update({c.lower(): ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"})
ESTENDIDAS = {0x2D, 0x2E, 0x24, 0x23, 0x21, 0x22, 0x26, 0x28, 0x25, 0x27, 0x6F}


def ler_teclas(texto):
    """'Ctrl+Num 1' -> [0x11, 0x61]. Aceita o jeito que o Fling escreve as teclas."""
    t = texto.lower().replace(" ", "").replace("numpad", "num").replace("num+", "num#")
    codigos = []
    for nome in t.split("+"):
        nome = nome.replace("num#", "num+")
        if nome not in VK:
            raise ValueError(f"Tecla desconhecida: {texto.strip()!r}")
        codigos.append(VK[nome])
    return codigos


def apertar(texto, segurar=0.08):
    # segura um pouco: trainers que leem o teclado em ciclos perdem toques rápidos demais
    codigos = ler_teclas(texto)
    u = ctypes.windll.user32
    for vk in codigos:
        u.keybd_event(vk, u.MapVirtualKeyW(vk, 0), 1 if vk in ESTENDIDAS else 0, 0)
    time.sleep(segurar)
    for vk in reversed(codigos):
        u.keybd_event(vk, u.MapVirtualKeyW(vk, 0), (1 if vk in ESTENDIDAS else 0) | 2, 0)


# ---------- biblioteca ----------
def carregar():
    if not BIBLIOTECA.exists():
        return []
    return json.loads(BIBLIOTECA.read_text(encoding="utf-8"))


def salvar(jogos):
    tmp = BIBLIOTECA.with_suffix(".tmp")  # grava em arquivo temporário para não corromper a biblioteca
    tmp.write_text(json.dumps(jogos, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, BIBLIOTECA)


def ler_cheats(texto):
    """Uma linha por cheat: 'Vida infinita = F1'."""
    cheats = []
    for linha in texto.splitlines():
        if not linha.strip():
            continue
        if "=" not in linha:
            raise ValueError(f"Falta o '=' na linha: {linha.strip()!r}")
        nome, tecla = (p.strip() for p in linha.rsplit("=", 1))
        ler_teclas(tecla)  # valida antes de salvar
        cheats.append({"nome": nome, "tecla": tecla})
    return cheats


# ---------- leitura do trainer do Fling ----------
LINHA_FLING = re.compile(
    r"^\s*((?:(?:Ctrl|Alt|Shift)\s*\+\s*)*(?:Num\s*[0-9.+\-*/]|F\d{1,2}|Home|End|Insert|Delete|Page\s?Up|Page\s?Down|[A-Z0-9]))"
    r"\s+-\s+([A-Za-z].*)$")
# shortcut: tipo adivinhado pelo nome em inglês; se errar, o card só vira botão em vez de chave
ACAO = re.compile(r"^(Edit|Add|Sub|Teleport|Save|Undo|Restore|Timer|Change|Refill|Spawn|Give|Kill|Reset|Heal|Clear|Unlock|Disable All|Adicionar|Editar|Mudar|Trocar|Teleportar|Salvar|Desfazer|Restaurar|Desbloquear|Desligar tudo|Multiplicar)\b"
                  r"|^Daytime\s*[+-]", re.I)


def tipo_cheat(nome):
    return "acao" if ACAO.match(nome) else "chave"


def nome_do_jogo(caminho):
    """'Red Dead Redemption 2 v1.0-v1491.50 Plus 12 Trainer.exe' -> 'Red Dead Redemption 2'."""
    return re.sub(r"\s+(v\d.*|Plus\s+\d+.*|Trainer)$", "", Path(caminho).stem, flags=re.I).strip()


def ler_trainer(caminho):
    """Lê a lista 'Tecla - Cheat **observação' que o Fling grava dentro do .exe (sem executar)."""
    b = Path(caminho).read_bytes()
    textos = [s.decode("utf-16le") for s in re.findall(rb"(?:[\t\n\r -~]\x00){8,}", b)]
    textos += [s.decode("ascii") for s in re.findall(rb"[\t\n\r -~]{8,}", b)]
    cheats, vistas = [], set()
    for linha in (l for t in textos for l in t.splitlines()):
        m = LINHA_FLING.match(linha)
        if not m:
            continue
        tecla = " ".join(m.group(1).split())
        chave = tecla.lower().replace(" ", "")
        try:
            ler_teclas(tecla)
        except ValueError:
            continue
        nome, _, info = m.group(2).partition("**")
        nome = re.sub(r"<[^>]*>", "", nome).strip()
        if chave in vistas or len(nome) < 3:
            continue
        vistas.add(chave)
        cheats.append({"nome": nome, "tecla": tecla, "info": info.replace("\\n", " ").strip(), "tipo": tipo_cheat(nome)})
    return cheats


def completar(cheats, trainer):
    """Junta o que o usuário editou com as observações lidas do trainer (pela tecla)."""
    lidos = {}
    if trainer and Path(trainer).is_file():
        lidos = {c["tecla"].lower().replace(" ", ""): c for c in ler_trainer(trainer)}
    for c in cheats:
        orig = lidos.get(c["tecla"].lower().replace(" ", ""), {})
        c.update(info=orig.get("info", ""), tipo=tipo_cheat(orig.get("nome", c["nome"])))
    return cheats


def abrir(caminho):
    """ShellExecute: pede o UAC quando o trainer exige e aceita links steam://."""
    pasta = None if "://" in caminho else str(Path(caminho).parent)
    r = ctypes.windll.shell32.ShellExecuteW(None, "open", caminho, None, pasta, 1)
    if r <= 32:
        raise OSError(f"Não consegui abrir {caminho} (código {r})")


# ---------- trainer escondido: o Prisma é a tela, o trainer roda por trás ----------
class SEI(ctypes.Structure):  # SHELLEXECUTEINFOW
    _fields_ = [("cbSize", ctypes.c_ulong), ("fMask", ctypes.c_ulong), ("hwnd", ctypes.c_void_p),
                ("lpVerb", ctypes.c_wchar_p), ("lpFile", ctypes.c_wchar_p), ("lpParameters", ctypes.c_wchar_p),
                ("lpDirectory", ctypes.c_wchar_p), ("nShow", ctypes.c_int), ("hInstApp", ctypes.c_void_p),
                ("lpIDList", ctypes.c_void_p), ("lpClass", ctypes.c_wchar_p), ("hkeyClass", ctypes.c_void_p),
                ("dwHotKey", ctypes.c_ulong), ("hIcon", ctypes.c_void_p), ("hProcess", ctypes.c_void_p)]


ENUM = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
rodando = {}      # id do jogo -> (handle do processo, pid)
visiveis = set()  # ids cujo trainer o usuário pediu para ver
escondidas = {}   # id do jogo -> janelas que o Prisma escondeu (só elas voltam no "Ver trainer")


def janelas_do(pid):
    u32, achadas = ctypes.windll.user32, []

    def cb(h, _):
        p = ctypes.c_ulong()
        u32.GetWindowThreadProcessId(ctypes.c_void_p(h), ctypes.byref(p))
        if p.value == pid:
            achadas.append(h)
        return True
    u32.EnumWindows(ENUM(cb), 0)
    return achadas


def vivo(id_):
    return id_ in rodando and ctypes.windll.kernel32.WaitForSingleObject(ctypes.c_void_p(rodando[id_][0]), 0) == 0x102


def vigiar(id_, hproc, pid):
    """Esconde toda janela que o trainer abrir, enquanto ele estiver rodando."""
    u32, inicio = ctypes.windll.user32, time.time()
    while vivo(id_) and rodando[id_][1] == pid:
        if id_ not in visiveis:
            for h in janelas_do(pid):
                if u32.IsWindowVisible(ctypes.c_void_p(h)):
                    u32.ShowWindow(ctypes.c_void_p(h), 0)  # SW_HIDE
                    escondidas.setdefault(id_, set()).add(h)
        time.sleep(0.15 if time.time() - inicio < 20 else 1)


def iniciar_trainer(id_, caminho):
    if vivo(id_):
        return
    s = SEI(cbSize=ctypes.sizeof(SEI), fMask=0x40, lpVerb="open", lpFile=caminho,  # 0x40: devolve o processo
            lpDirectory=str(Path(caminho).parent), nShow=0)
    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(s)):
        raise OSError(f"Não consegui abrir o trainer (erro {ctypes.GetLastError()})")
    pid = ctypes.windll.kernel32.GetProcessId(ctypes.c_void_p(s.hProcess))
    rodando[id_] = (s.hProcess, pid)
    import threading
    threading.Thread(target=vigiar, args=(id_, s.hProcess, pid), daemon=True).start()


def fechar_trainers():
    """Fecha com educação (WM_CLOSE) para o trainer desfazer as mudanças no jogo; força só se travar."""
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    for id_, (hproc, pid) in list(rodando.items()):
        if not vivo(id_):
            continue
        for h in janelas_do(pid):
            u32.PostMessageW(ctypes.c_void_p(h), 0x10, 0, 0)
        if k32.WaitForSingleObject(ctypes.c_void_p(hproc), 3000) == 0x102:
            k32.TerminateProcess(ctypes.c_void_p(hproc), 0)


def admin():
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def reabrir_como_admin(id_):
    """Um único aviso do Windows: o Prisma volta como administrador já abrindo o trainer do jogo."""
    args = f"--trainer {id_}" if CONGELADO else f'"{Path(__file__).resolve()}" --trainer {id_}'
    r = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, args, str(PASTA), 1)
    if r <= 32:
        raise OSError("Sem permissão de administrador o Prisma não consegue controlar o trainer.")


# ---------- ponte com a interface ----------
janela = None
inicial = None  # jogo a selecionar quando o Prisma volta como administrador


# ---------- artes e local do jogo ----------
PASTA_ARTES = PASTA / "capas"
CDN = "https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{}/{}"


def baixar(url, destino, chave=None):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "PrismaTrainers"} | ({"Authorization": f"Bearer {chave}"} if chave else {}))
    with urllib.request.urlopen(req, timeout=8) as r:
        dados = r.read()
    if destino is None:
        return json.loads(dados)
    PASTA_ARTES.mkdir(exist_ok=True)
    destino.write_bytes(dados)
    return str(destino)


def steam_raiz():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            return Path(winreg.QueryValueEx(k, "SteamPath")[0])
    except OSError:
        return None


def steam_instalados():
    """{appid: (nome, pasta)} de todas as bibliotecas da Steam."""
    raiz, achados = steam_raiz(), {}
    if not raiz:
        return achados
    vdf = raiz / "steamapps" / "libraryfolders.vdf"
    libs = [Path(p.replace("\\\\", "\\")) for p in re.findall(r'"path"\s+"([^"]+)"', vdf.read_text("utf-8", "ignore"))] if vdf.exists() else [raiz]
    for lib in libs:
        for acf in (lib / "steamapps").glob("appmanifest_*.acf"):
            t = acf.read_text("utf-8", "ignore")
            campo = lambda c: (re.search(rf'"{c}"\s+"([^"]*)"', t) or [None, ""])[1]
            achados[campo("appid")] = (campo("name"), str(lib / "steamapps" / "common" / campo("installdir")))
    return achados


def simples(nome):
    return re.sub(r"[^a-z0-9]", "", nome.lower())


def achar_appid(nome):
    nome = re.sub(r"\(.*?\)", "", nome).strip()  # "Dark Souls II (refeito)" busca "Dark Souls II"
    for appid, (n, _) in steam_instalados().items():
        if simples(n) == simples(nome):
            return appid
    import urllib.parse
    r = baixar("https://store.steampowered.com/api/storesearch/?l=english&cc=US&term=" + urllib.parse.quote(nome), None)
    itens = r.get("items") or []
    return str(itens[0]["id"]) if itens else None


def artes_steam(appid):
    """Capa vertical e imagem larga: do cache da Steam no PC, senão da loja."""
    cache, saida = (steam_raiz() or Path("-")) / "appcache" / "librarycache" / appid, {}
    for chave, arquivo, online in (("capa", "library_600x900.jpg", "library_600x900_2x.jpg"), ("fundo", "library_hero.jpg", "library_hero.jpg")):
        local = next(cache.rglob(arquivo), None) if cache.exists() else None
        destino = PASTA_ARTES / f"{appid}_{chave}.jpg"  # cópia própria: a Steam limpa o cache dela
        try:
            if local:
                PASTA_ARTES.mkdir(exist_ok=True)
                destino.write_bytes(local.read_bytes())
                saida[chave] = str(destino)
            else:
                saida[chave] = baixar(CDN.format(appid, online), destino)
        except Exception:
            pass
    return saida


def icone_do_exe(arquivo, destino, indice=0):
    """Ícone em alta (256 px) de um .exe ou .ico, igual ao da área de trabalho."""
    import clr
    clr.AddReference("System.Drawing")
    from System import IntPtr
    from System.Drawing import Icon
    from System.Drawing.Imaging import ImageFormat
    PASTA_ARTES.mkdir(exist_ok=True)
    h, ident = ctypes.c_void_p(), ctypes.c_uint()
    achou = ctypes.windll.user32.PrivateExtractIconsW(str(arquivo), int(indice), 256, 256, ctypes.byref(h), ctypes.byref(ident), 1, 0)
    if achou != 1 or not h.value:
        Icon.ExtractAssociatedIcon(str(arquivo)).ToBitmap().Save(str(destino), ImageFormat.Png)
    else:
        Icon.FromHandle(IntPtr(h.value)).ToBitmap().Save(str(destino), ImageFormat.Png)
        ctypes.windll.user32.DestroyIcon(h)
    return str(destino)


ROMANOS = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9"}
SOBRAM = {"the", "of", "a", "and", "play", "edition", "collection", "definitive", "atalho"}


def palavras(nome):
    nome = re.sub(r"\(.*?\)", " ", nome.lower())
    return {ROMANOS.get(p, p) for p in re.findall(r"[a-z0-9]+", nome)} - SOBRAM


def ler_atalho(caminho):
    """(destino, arquivo do ícone, índice) de um atalho .lnk ou .url."""
    if caminho.suffix.lower() == ".url":
        b = caminho.read_bytes()  # a Epic grava em UTF-16, a Steam em UTF-8
        t = b.decode("utf-16") if b.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)) else b.decode("utf-8", "ignore")
        campo = lambda c: (re.search(rf"^{c}=(.*)$", t, re.M) or [None, ""])[1].strip()
        return campo("URL"), campo("IconFile"), int(campo("IconIndex") or 0)
    import subprocess
    cmd = f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{str(caminho).replace(chr(39), chr(39)*2)}'); $s.TargetPath; $s.IconLocation"
    saida = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True,
                           creationflags=0x08000000).stdout.splitlines() + ["", ""]
    alvo, icone = saida[0].strip(), saida[1].strip()
    arquivo, _, idx = icone.rpartition(",")
    return alvo, (arquivo or alvo), int(idx) if idx.lstrip("-").isdigit() else 0


def atalho_do_jogo(nome):
    """O atalho da área de trabalho que mais combina com o nome do jogo."""
    alvo, melhor = palavras(nome), (0, None)
    for pasta in (Path.home() / "Desktop", Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop"):
        for a in list(pasta.glob("*.lnk")) + list(pasta.glob("*.url")):
            p = palavras(a.stem)
            comum = len(alvo & p)
            nota = comum / min(len(alvo), len(p)) if comum >= 2 or alvo == p else 0
            if nota >= 0.75 and nota > melhor[0]:
                melhor = (nota, a)
    return melhor[1]


def sugerir_artes(jogo):
    """Preenche capa, fundo, ícone, link e local do jogo no que estiver vazio."""
    jogo["sugerido"] = 2
    try:
        appid = jogo.get("appid") or achar_appid(jogo["nome"])  # appid salvo vence a busca (ex.: GTA V Legacy)
    except Exception:
        appid = None
    jogo["appid"] = appid or ""
    if appid:
        for k, v in artes_steam(appid).items():
            jogo[k] = jogo.get(k) or v
        nome_pasta = steam_instalados().get(appid)
        if nome_pasta and not jogo.get("jogo"):
            jogo["jogo"], jogo["pasta"] = f"steam://rungameid/{appid}", nome_pasta[1]
    atalho = atalho_do_jogo(jogo["nome"])
    if atalho:
        try:
            alvo, arq_icone, idx = ler_atalho(atalho)
            if re.search(r"language|changer|config|setup|settings", Path(alvo).name, re.I) and arq_icone.lower().endswith(".exe"):
                alvo = arq_icone  # atalho aponta para uma ferramenta (ex.: trocador de idioma): o jogo é o .exe do ícone
            if not jogo.get("jogo") and alvo:
                jogo["jogo"] = alvo
                if alvo.lower().endswith(".exe"):
                    jogo["pasta"] = str(Path(alvo).parent)
            if not jogo.get("icone") and arq_icone and Path(arq_icone).exists():
                jogo["icone"] = icone_do_exe(arq_icone, PASTA_ARTES / f"{jogo['id']}_icone.png", idx)
        except Exception as e:
            print("atalho:", atalho, e)
    exe = jogo.get("jogo", "")
    if not jogo.get("icone") and exe.lower().endswith(".exe") and Path(exe).exists():
        jogo["icone"] = icone_do_exe(exe, PASTA_ARTES / f"{jogo['id']}_icone.png")
    if not jogo.get("capa"):
        jogo["capa"] = jogo.get("icone", "")
    return jogo


def atualizar(id_, fn):
    jogos = carregar()
    jogo = next(j for j in jogos if j["id"] == id_)
    fn(jogo)
    salvar(jogos)
    return jogo


class Api:
    def listar(self):
        return carregar()

    def sugerir(self, id_, refazer=False):
        def f(j):
            if refazer:
                j["capa"] = j["fundo"] = ""
            sugerir_artes(j)
        return atualizar(id_, f)

    def local(self, id_, acao):
        """Local do jogo, como no Wand: abrir a pasta ou escolher o .exe."""
        j = next(x for x in carregar() if x["id"] == id_)
        if acao == "abrir":
            alvo = j.get("pasta") or (str(Path(j["jogo"]).parent) if j.get("jogo", "").lower().endswith(".exe") else "")
            if alvo and Path(alvo).exists():
                os.startfile(alvo)
                return True
            return False
        exe = self.escolher_arquivo("exe")
        if not exe:
            return None
        def f(x):
            x["jogo"], x["pasta"] = exe, str(Path(exe).parent)
            x["icone"] = ""
            if x.get("capa", "").endswith("_icone.png"):
                x["capa"] = ""
            sugerir_artes(x)
        return atualizar(id_, f)

    def abrir_sgdb(self):
        abrir("https://www.steamgriddb.com/profile/preferences/api")

    def sgdb_chave(self, chave=None):
        if chave is not None:
            self.preferencia("sgdb_chave", chave.strip())
        return bool(ler_cfg().get("sgdb_chave"))

    def sgdb_opcoes(self, id_, tipo):
        """Opções da comunidade no SteamGridDB: tipo 'capa' (600x900) ou 'fundo' (heroes)."""
        import urllib.parse
        chave, j = ler_cfg().get("sgdb_chave"), next(x for x in carregar() if x["id"] == id_)
        base = "https://www.steamgriddb.com/api/v2/"
        achados = baixar(base + "search/autocomplete/" + urllib.parse.quote(j["nome"]), None, chave).get("data") or []
        if not achados:
            return []
        rota = f"grids/game/{achados[0]['id']}?dimensions=600x900" if tipo == "capa" else f"heroes/game/{achados[0]['id']}"
        return [{"url": d["url"], "thumb": d["thumb"]} for d in (baixar(base + rota, None, chave).get("data") or [])[:40]]

    def usar_arte(self, id_, url, tipo):
        destino = PASTA_ARTES / f"{id_}_{tipo}_{uuid.uuid4().hex[:4]}{Path(url.split('?')[0]).suffix or '.png'}"
        caminho = baixar(url, destino)
        return atualizar(id_, lambda j: j.__setitem__(tipo, caminho))

    def salvar_jogo(self, jogo):
        jogo["cheats"] = completar(ler_cheats(jogo.pop("cheats_texto", "")), jogo.get("trainer"))
        jogos = carregar()
        if not jogo.get("id"):
            jogo["id"] = uuid.uuid4().hex[:8]
            jogos.append(jogo)
        else:  # o formulário não tem todos os campos: fundo, pasta e "sugerido" vêm do que já estava salvo
            antigo = next(j for j in jogos if j["id"] == jogo["id"])
            if jogo.get("jogo") != antigo.get("jogo"):
                antigo["pasta"] = str(Path(jogo["jogo"]).parent) if jogo.get("jogo", "").lower().endswith(".exe") else ""
            jogo = antigo | jogo
            jogos = [jogo if j["id"] == jogo["id"] else j for j in jogos]
        salvar(jogos)
        return jogo

    def ler_trainer(self, caminho):
        return {"nome": nome_do_jogo(caminho), "cheats": ler_trainer(caminho)}

    def importar_pasta(self):
        wv = sys.modules["webview"]
        modo = getattr(getattr(wv, "FileDialog", None), "FOLDER", None) or wv.FOLDER_DIALOG
        r = janela.create_file_dialog(modo, directory=PASTA_TRAINERS)
        if not r:
            return None
        jogos = carregar()
        ja = {str(Path(j["trainer"])).lower() for j in jogos}
        novos, sem_lista = [], []
        for exe in sorted(Path(r[0]).rglob("*.exe")):
            if "trainer" not in exe.name.lower() or str(exe).lower() in ja:
                continue
            cheats = ler_trainer(exe)
            if not cheats:
                sem_lista.append(nome_do_jogo(exe))
            novos.append({"id": uuid.uuid4().hex[:8], "nome": nome_do_jogo(exe), "trainer": str(exe),
                          "jogo": "", "capa": "", "cheats": cheats})
        salvar(jogos + novos)
        return {"novos": len(novos), "sem_lista": sem_lista}

    def excluir_jogo(self, id_):
        salvar([j for j in carregar() if j["id"] != id_])

    def escolher_arquivo(self, tipo):
        filtros = {"exe": ("Programas (*.exe)",), "imagem": ("Imagens (*.png;*.jpg;*.jpeg;*.webp)",)}
        modo = getattr(getattr(sys.modules["webview"], "FileDialog", None), "OPEN", None) or sys.modules["webview"].OPEN_DIALOG
        r = janela.create_file_dialog(modo, directory=PASTA_TRAINERS if tipo == "exe" else "", file_types=filtros[tipo])
        return r[0] if r else None

    def capa(self, caminho):
        if not caminho or not Path(caminho).exists():
            return None
        tipo = mimetypes.guess_type(caminho)[0] or "image/png"
        return f"data:{tipo};base64,{base64.b64encode(Path(caminho).read_bytes()).decode()}"

    def jogar(self, id_, com_jogo=True):
        jogo = next(j for j in carregar() if j["id"] == id_)
        if com_jogo and jogo.get("jogo"):
            abrir(jogo["jogo"])  # antes de virar administrador: a Steam não gosta de abrir como admin
        if not jogo.get("trainer"):
            return "ok"
        if not admin():
            reabrir_como_admin(id_)
            fechar_trainers()
            janela.destroy()
            return "reabrindo"
        iniciar_trainer(id_, jogo["trainer"])
        return "ok"

    def trainer_aberto(self, id_):
        return vivo(id_)

    def ver_trainer(self, id_, ver):
        """Mostra a janela do trainer (para digitar um valor, por exemplo) ou esconde de novo."""
        (visiveis.add if ver else visiveis.discard)(id_)
        if vivo(id_):
            u32 = ctypes.windll.user32
            principais = [h for h in janelas_do(rodando[id_][1])  # janelas de verdade: com título e sem dona
                          if not u32.GetWindow(ctypes.c_void_p(h), 4) and u32.GetWindowTextLengthW(ctypes.c_void_p(h))]
            for h in escondidas.get(id_) or principais:
                ctypes.windll.user32.ShowWindow(ctypes.c_void_p(h), 5 if ver else 0)
                if ver:
                    ctypes.windll.user32.SetForegroundWindow(ctypes.c_void_p(h))
        return ver

    def fechar_trainer(self, id_):
        if vivo(id_):
            hproc, pid = rodando[id_]
            for h in janelas_do(pid):
                ctypes.windll.user32.PostMessageW(ctypes.c_void_p(h), 0x10, 0, 0)
            if ctypes.windll.kernel32.WaitForSingleObject(ctypes.c_void_p(hproc), 3000) == 0x102:
                ctypes.windll.kernel32.TerminateProcess(ctypes.c_void_p(hproc), 0)

    def inicio(self):
        return inicial

    def cheat(self, tecla):
        apertar(tecla)

    def minimizar(self):
        janela.minimize()

    def fechar(self):
        janela.destroy()

    # ---------- janela sem borda: arrastar, redimensionar, maximizar ----------
    def arrastar(self, ht):
        """ht: 2 = mover; 10 a 17 = bordas e cantos. O próprio Windows conduz o movimento."""
        from System import Action
        u32, h = ctypes.windll.user32, hwnd()

        def na_janela():  # precisa rodar na linha da janela, dona do mouse
            u32.ReleaseCapture()
            u32.SendMessageW(h, 0xA1, int(ht), 0)  # WM_NCLBUTTONDOWN

        janela.native.BeginInvoke(Action(na_janela))

    def maximizar(self):
        u32 = ctypes.windll.user32
        u32.ShowWindow(hwnd(), 9 if u32.IsZoomed(hwnd()) else 3)
        return self.maximizada()

    def maximizada(self):
        return bool(ctypes.windll.user32.IsZoomed(hwnd()))

    def preferencia(self, chave, valor=None):
        cfg = ler_cfg()
        if valor is not None:
            cfg[chave] = valor
            gravar_cfg(cfg)
        return cfg.get(chave)


CFG = PASTA / "janela.json"


def ler_cfg():
    return json.loads(CFG.read_text(encoding="utf-8")) if CFG.exists() else {}


def gravar_cfg(cfg):
    CFG.write_text(json.dumps(cfg), encoding="utf-8")


def hwnd():
    return int(janela.native.Handle.ToInt64())


class RECT(ctypes.Structure):
    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]


def guardar_geometria():
    """Ao fechar: lembra onde e de que tamanho a janela estava (pixels reais, qualquer monitor)."""
    u32 = ctypes.windll.user32
    h = hwnd()
    cfg = ler_cfg()
    cfg["maximizada"] = bool(u32.IsZoomed(h))
    if not cfg["maximizada"] and not u32.IsIconic(h):
        r = RECT()
        u32.GetWindowRect(h, ctypes.byref(r))
        cfg["ret"] = [r.l, r.t, r.r - r.l, r.b - r.t]
    elif cfg["maximizada"]:  # guarda em qual monitor estava maximizada
        r = RECT()
        u32.GetWindowRect(h, ctypes.byref(r))
        cx, cy = (r.l + r.r) // 2, (r.t + r.b) // 2
        x, y, w, hh = cfg.get("ret", [cx - 500, cy - 300, 1000, 600])
        if not (x <= cx <= x + w and y <= cy <= y + hh):  # janela restaurada fica no mesmo monitor
            cfg["ret"] = [cx - w // 2, cy - hh // 2, w, hh]
    gravar_cfg(cfg)


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", ctypes.c_ulong)]


WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t)
_encaixe = {}  # guarda as funções vivas: se o Python as recolher, a janela trava


def ativar_encaixe():
    """Moldura nativa invisível: o Windows passa a oferecer o Encaixe (topo maximiza, lados dividem)."""
    u32 = ctypes.windll.user32
    u32.GetWindowLongPtrW.restype = u32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
    u32.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
    u32.CallWindowProcW.restype = ctypes.c_ssize_t
    u32.CallWindowProcW.argtypes = [ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    h = hwnd()
    estilo = u32.GetWindowLongPtrW(ctypes.c_void_p(h), -16)
    # WS_CAPTION | WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX: o que o Encaixe exige
    u32.SetWindowLongPtrW(h, -16, estilo | 0x00C00000 | 0x00040000 | 0x00020000 | 0x00010000)

    def proc(hw, msg, wp, lp):
        if msg == 0x0083 and wp:  # WM_NCCALCSIZE: a área do app ocupa a janela toda (moldura some)
            if u32.IsZoomed(ctypes.c_void_p(hw)):  # maximizado: cabe na área útil, sem cobrir a barra de tarefas
                mi = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
                u32.GetMonitorInfoW(u32.MonitorFromWindow(ctypes.c_void_p(hw), 2), ctypes.byref(mi))
                ctypes.cast(lp, ctypes.POINTER(RECT))[0] = mi.rcWork
            return 0
        return u32.CallWindowProcW(_encaixe["antigo"], hw, msg, wp, lp)

    _encaixe["novo"] = WNDPROC(proc)
    _encaixe["antigo"] = u32.SetWindowLongPtrW(h, -4, ctypes.cast(_encaixe["novo"], ctypes.c_void_p).value)
    u32.SetWindowPos(ctypes.c_void_p(h), None, 0, 0, 0, 0, 0x0020 | 0x0002 | 0x0001 | 0x0004 | 0x0010)  # FRAMECHANGED


def restaurar_geometria():
    u32 = ctypes.windll.user32
    cfg = ler_cfg()
    if "ret" in cfg:
        x, y, w, h = cfg["ret"]
        r = RECT(x, y, x + w, y + h)
        if u32.MonitorFromRect(ctypes.byref(r), 0):  # 0 = o monitor ainda existe; senão abre no padrão
            u32.SetWindowPos(hwnd(), 0, x, y, w, h, 0x0004 | 0x0010)  # SWP_NOZORDER | SWP_NOACTIVATE
    if cfg.get("maximizada"):
        u32.ShowWindow(hwnd(), 3)


def autoteste():
    assert ler_teclas("F1") == [0x70]
    assert ler_teclas("Ctrl+Num 1") == [0x11, 0x61]
    assert ler_teclas("Alt + Numpad 0") == [0x12, 0x60]
    assert ler_teclas("Num +") == [0x6B]
    assert ler_teclas("Ctrl+F12") == [0x11, 0x7B]
    assert ler_teclas("Ctrl+Num +") == [0x11, 0x6B]
    assert ler_cheats("Vida infinita = F1\n\nDinheiro = Ctrl+Num 2") == [
        {"nome": "Vida infinita", "tecla": "F1"}, {"nome": "Dinheiro", "tecla": "Ctrl+Num 2"}]
    assert ler_teclas("Alt+Num .") == [0x12, 0x6E] and ler_teclas("Ctrl+Num -") == [0x11, 0x6D]
    assert nome_do_jogo(r"C:\x\Red Dead Redemption 2 v1.0-v1491.50 Plus 12 Trainer.exe") == "Red Dead Redemption 2"
    assert tipo_cheat("Edit Money") == "acao" and tipo_cheat("Infinite Health") == "chave"
    assert tipo_cheat("Adicionar 1 VGR") == "acao" and tipo_cheat("Desligar tudo") == "acao" and tipo_cheat("Vida infinita") == "chave"
    import tempfile
    falso = Path(tempfile.gettempdir()) / "prisma_teste_trainer.exe"
    bloco = "数字键 1 - 无敌\r\nNum 1 - God Mode **When activated.\\nOk\r\nAlt+Num + - Daytime +1 Hour\r\nA - \r\n"
    falso.write_bytes(b"MZ\x00\x01" + bloco.encode("utf-16le") + b"\x00\x00Num 2 - Infinite Ammo\x00")
    lidos = ler_trainer(falso)
    falso.unlink()
    assert [(c["tecla"], c["nome"], c["tipo"]) for c in lidos] == [
        ("Num 1", "God Mode", "chave"), ("Alt+Num +", "Daytime +1 Hour", "acao"), ("Num 2", "Infinite Ammo", "chave")], lidos
    assert lidos[0]["info"] == "When activated. Ok"
    for ruim in ("Hiper", "Ctrl+Banana"):
        try:
            ler_teclas(ruim)
            raise AssertionError(ruim)
        except ValueError:
            pass
    assert simples("Grand Theft Auto V®") == "grandtheftautov"
    assert isinstance(steam_instalados(), dict)
    assert palavras("MGS V - THE PHANTOM PAIN") == {"mgs", "5", "phantom", "pain"}
    assert palavras("Dark Souls II (refeito)") == {"dark", "souls", "2"}
    print("autoteste ok")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        autoteste()
        sys.exit()
    u32 = ctypes.windll.user32

    def trazer_para_frente():
        h = u32.FindWindowW(None, "Prisma Trainers")
        if not h:
            return False
        # o Windows só deixa roubar o foco depois de uma tecla; um toque de Alt libera (truque padrão)
        u32.keybd_event(0x12, 0, 0, 0)
        u32.keybd_event(0x12, 0, 2, 0)
        u32.ShowWindow(h, 9)
        u32.SetWindowPos(h, -1, 0, 0, 0, 0, 3)  # sempre no topo...
        u32.SetWindowPos(h, -2, 0, 0, 0, 0, 3)  # ...e volta ao normal, já por cima das outras
        u32.SetForegroundWindow(h)
        return True

    if sys.stderr is None:  # pythonw não tem console: erros vão para prisma.log
        sys.stdout = sys.stderr = open(PASTA / "prisma.log", "a", encoding="utf-8", buffering=1)
    print(time.strftime("%d/%m %H:%M:%S"), "abrindo", "(administrador)" if admin() else "", flush=True)
    if "--trainer" in sys.argv:  # voltou como administrador: espera a cópia antiga fechar e abre o trainer
        inicial = sys.argv[sys.argv.index("--trainer") + 1]
        for _ in range(50):
            if not u32.FindWindowW(None, "Prisma Trainers"):
                break
            time.sleep(0.1)
    if trazer_para_frente():  # já estava aberto: não abre outra cópia escondida
        print("  já estava aberto: só trouxe para a frente", flush=True)
        sys.exit()
    import webview
    janela = webview.create_window("Prisma Trainers", str(RECURSOS / "interface.html"), js_api=Api(),
                                   width=1180, height=740, min_size=(520, 420),
                                   frameless=True, easy_drag=False, background_color="#0b0d1a")

    def ao_mostrar():
        from System import Action
        from System.Drawing import Icon

        def icone():
            janela.native.Icon = Icon(str(RECURSOS / "prisma.ico"))
        janela.native.Invoke(Action(icone))
        janela.native.Invoke(Action(ativar_encaixe))  # trocar o tratamento da janela só na linha dela
        restaurar_geometria()

    # nome próprio na barra de tarefas: assim ela mostra o ícone do Prisma, não o do Python
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Prisma.Launcher")
    janela.events.shown += ao_mostrar
    janela.events.closing += guardar_geometria
    janela.events.closing += fechar_trainers

    def carregada():
        print("  janela carregada:", trazer_para_frente(), flush=True)
        if inicial:
            jogo = next((j for j in carregar() if j["id"] == inicial), None)
            if jogo and jogo.get("trainer"):
                iniciar_trainer(inicial, jogo["trainer"])
                print("  trainer escondido:", jogo["nome"], flush=True)

    janela.events.loaded += carregada
    webview.start()
    print("  fechado", flush=True)
