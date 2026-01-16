import os
import asyncio
import json
from datetime import datetime
from telethon import TelegramClient
from telethon.tl.types import User
from dotenv import load_dotenv
import pandas as pd
from mcp.server.fastmcp import FastMCP

# Percorso base dello script
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# Carica le variabili d'ambiente
load_dotenv(os.path.join(SCRIPT_DIR, '.env'))

API_ID = os.getenv('TELEGRAM_API_ID')
API_HASH = os.getenv('TELEGRAM_API_HASH')

# Percorso assoluto per il file di sessione
SESSION_PATH = os.path.join(SCRIPT_DIR, 'telegram_session')

# Inizializza MCP server
mcp = FastMCP("Telegram Contacts Manager")

# Client Telegram globale
client = None
contacts_cache = []  # Cache dei contatti scaricati
dialogs_cache = []   # Cache dei dialoghi

# Categorie valide per i contatti DeFi/Crypto
# IMPORTANTE: Non esiste "Other Crypto" - se non riesci a categorizzare,
# analizza la chat in dettaglio e fai ricerche online sul nome/azienda
VALID_CATEGORIES = [
    "Founder/Co-founder",      # Fondatori di progetti crypto
    "Developer",               # Sviluppatori, CTO, tech leads
    "Investor/VC",             # VC, angel investors, family offices
    "Business Development",    # BD, partnerships, sales
    "Auditor/Security",        # Security researchers, auditors
    "Marketing/Growth",        # Marketing, growth, PR
    "Exchange/CEX/DEX",        # Persone che lavorano per exchange
    "Community Manager",       # Community managers, moderators
    "Infrastructure/Node Operator",  # Validators, node operators
    "Market Maker",            # Market makers, liquidity providers
    "Media/KOL/Influencer",    # Giornalisti crypto, influencers
    "Researcher/Analyst",      # Ricercatori, analisti
    "Trader",                  # Traders professionisti
    "Designer/Product",        # UI/UX designers, product managers
    "Legal/Compliance",        # Avvocati, compliance officers
]


def get_client():
    """Ottiene o crea il client Telegram."""
    global client
    if client is None:
        client = TelegramClient(SESSION_PATH, API_ID, API_HASH)
    return client


@mcp.tool()
async def telegram_connect() -> str:
    """
    Connette a Telegram. Esegui questo come primo comando.
    La prima volta ti chiederà numero di telefono e codice di verifica nel terminale.
    """
    try:
        tg_client = get_client()
        await tg_client.connect()
        if not await tg_client.is_user_authorized():
            return "❌ Sessione non autorizzata. Esegui manualmente: python telegram_mcp_server.py per fare login"
        me = await tg_client.get_me()
        return f"✅ Connesso come: {me.first_name} (@{me.username})"
    except Exception as e:
        return f"❌ Errore connessione: {str(e)}"


@mcp.tool()
async def telegram_disconnect() -> str:
    """Disconnette da Telegram."""
    global client
    if client:
        await client.disconnect()
        client = None
        return "✅ Disconnesso da Telegram"
    return "⚠️ Non eri connesso"


@mcp.tool()
async def telegram_count_contacts() -> str:
    """
    Conta quanti contatti hai su Telegram (veloce).
    Esegui questo prima di telegram_load_contacts_batch per sapere quanti batch servono.
    """
    global dialogs_cache

    tg_client = get_client()
    if not tg_client.is_connected():
        await tg_client.connect()

    dialogs = await tg_client.get_dialogs()
    user_dialogs = [d for d in dialogs if d.is_user and not d.entity.bot]
    dialogs_cache = user_dialogs

    return f"📱 Hai {len(user_dialogs)} contatti. Usa telegram_load_contacts_batch(start, end) per caricarli a gruppi di 20-30."


@mcp.tool()
async def telegram_load_contacts_batch(start: int = 0, end: int = 30) -> str:
    """
    Carica un batch di contatti (da start a end).
    Usa questo per caricare i contatti in gruppi e vedere il progresso.

    Args:
        start: Indice di partenza (default 0)
        end: Indice finale (default 30)
    """
    global contacts_cache, dialogs_cache

    tg_client = get_client()
    if not tg_client.is_connected():
        await tg_client.connect()

    # Se non abbiamo i dialoghi in cache, recuperali
    if not dialogs_cache:
        dialogs = await tg_client.get_dialogs()
        dialogs_cache = [d for d in dialogs if d.is_user and not d.entity.bot]

    total = len(dialogs_cache)
    end = min(end, total)

    batch_dialogs = dialogs_cache[start:end]

    for i, dialog in enumerate(batch_dialogs):
        user = dialog.entity

        # Ottieni bio
        bio = ""
        try:
            from telethon.tl.functions.users import GetFullUserRequest
            full = await tg_client(GetFullUserRequest(user.id))
            bio = full.full_user.about or ""
        except:
            pass

        # Ottieni data ultimo messaggio
        last_date = "N/A"
        try:
            async for msg in tg_client.iter_messages(user.id, limit=1):
                if msg.date:
                    last_date = msg.date.strftime('%Y-%m-%d')
        except:
            pass

        contact = {
            'id': user.id,
            'first_name': user.first_name or '',
            'last_name': user.last_name or '',
            'username': f"@{user.username}" if user.username else 'N/A',
            'bio': bio[:300] if bio else '',
            'last_message_date': last_date,
            'category': '',
            'company_protocol': '',
            'notes': ''
        }

        # Aggiungi o aggiorna nella cache
        existing = next((c for c in contacts_cache if c['id'] == contact['id']), None)
        if not existing:
            contacts_cache.append(contact)

        await asyncio.sleep(0.15)

    # Output
    progress = f"[{end}/{total}] = {int(end/total*100)}%"
    output = f"📥 Caricati contatti {start+1}-{end} di {total} {progress}\n\n"

    for i, dialog in enumerate(batch_dialogs):
        idx = start + i + 1
        c = next((x for x in contacts_cache if x['id'] == dialog.entity.id), None)
        if c:
            name = f"{c['first_name']} {c['last_name']}".strip()
            output += f"{idx}. {name} ({c['username']})\n"

    if end < total:
        output += f"\n➡️ Prossimo batch: telegram_load_contacts_batch({end}, {min(end+30, total)})"
    else:
        output += f"\n✅ Tutti i contatti caricati! Totale: {len(contacts_cache)}"

    return output


@mcp.tool()
async def telegram_get_all_contacts() -> str:
    """
    Recupera tutti i contatti con cui hai chattato su Telegram.
    Restituisce una lista con nome, username, bio e data ultimo messaggio.
    """
    global contacts_cache

    if not contacts_cache:
        return "❌ Nessun contatto in cache. Usa telegram_count_contacts() e poi telegram_load_contacts_batch() per caricarli."

    # Formatta output
    output = f"📱 {len(contacts_cache)} contatti in cache:\n\n"
    for i, c in enumerate(contacts_cache, 1):
        name = f"{c['first_name']} {c['last_name']}".strip()
        output += f"{i}. {name} ({c['username']})\n"
        if c['bio']:
            output += f"   Bio: {c['bio'][:100]}...\n"
        output += f"   Ultimo msg: {c['last_message_date']}\n\n"

    return output


@mcp.tool()
async def telegram_get_chat_messages(username_or_name: str, limit: int = 20) -> str:
    """
    Recupera gli ultimi messaggi con un contatto specifico.

    Args:
        username_or_name: Username (@esempio) o nome del contatto
        limit: Numero di messaggi da recuperare (default 20)
    """
    tg_client = get_client()
    if not tg_client.is_connected():
        await tg_client.connect()

    # Cerca il contatto
    search_term = username_or_name.lower().replace('@', '')
    target = None

    dialogs = await tg_client.get_dialogs()
    for dialog in dialogs:
        if dialog.is_user:
            user = dialog.entity
            username = (user.username or '').lower()
            full_name = f"{user.first_name or ''} {user.last_name or ''}".lower().strip()

            if search_term in username or search_term in full_name:
                target = user
                break

    if not target:
        return f"❌ Contatto '{username_or_name}' non trovato"

    # Recupera messaggi
    messages = []
    async for msg in tg_client.iter_messages(target.id, limit=limit):
        if msg.text:
            sender = "Tu" if msg.out else f"{target.first_name}"
            date = msg.date.strftime('%Y-%m-%d %H:%M') if msg.date else ''
            messages.append(f"[{date}] {sender}: {msg.text[:500]}")

    name = f"{target.first_name or ''} {target.last_name or ''}".strip()
    output = f"💬 Chat con {name} (@{target.username}):\n\n"
    output += "\n".join(messages)

    return output


@mcp.tool()
async def telegram_search_contacts(query: str) -> str:
    """
    Cerca tra i contatti per nome, username o bio.

    Args:
        query: Termine di ricerca
    """
    global contacts_cache

    if not contacts_cache:
        return "❌ Nessun contatto in cache. Esegui prima telegram_get_all_contacts()"

    query_lower = query.lower()
    results = []

    for c in contacts_cache:
        name = f"{c['first_name']} {c['last_name']}".lower()
        username = c['username'].lower()
        bio = c['bio'].lower()
        category = c.get('category', '').lower()

        if query_lower in name or query_lower in username or query_lower in bio or query_lower in category:
            results.append(c)

    if not results:
        return f"Nessun contatto trovato per '{query}'"

    output = f"🔍 Trovati {len(results)} contatti per '{query}':\n\n"
    for c in results:
        name = f"{c['first_name']} {c['last_name']}".strip()
        output += f"• {name} ({c['username']})\n"
        if c['bio']:
            output += f"  Bio: {c['bio'][:100]}\n"
        if c.get('category'):
            output += f"  Categoria: {c['category']}\n"
        output += "\n"

    return output


@mcp.tool()
async def telegram_categorize_contact(
    username_or_name: str,
    category: str,
    company_protocol: str = "",
    notes: str = ""
) -> str:
    """
    Assegna una categoria a un contatto.

    IMPORTANTE: Non usare mai "Other Crypto" o categorie generiche.
    Se non sai come categorizzare:
    1. Usa telegram_get_contact_details() per leggere la chat
    2. Cerca online il nome della persona o dell'azienda menzionata
    3. Se ancora non riesci, lascia il contatto senza categoria (sarà escluso dall'Excel)

    Categorie valide:
    - Founder/Co-founder: Fondatori di progetti crypto
    - Developer: Sviluppatori, CTO, tech leads
    - Investor/VC: VC, angel investors, family offices
    - Business Development: BD, partnerships, sales
    - Auditor/Security: Security researchers, auditors
    - Marketing/Growth: Marketing, growth, PR
    - Exchange/CEX/DEX: Persone che lavorano per exchange
    - Community Manager: Community managers, moderators
    - Infrastructure/Node Operator: Validators, node operators
    - Market Maker: Market makers, liquidity providers
    - Media/KOL/Influencer: Giornalisti crypto, influencers
    - Researcher/Analyst: Ricercatori, analisti
    - Trader: Traders professionisti
    - Designer/Product: UI/UX designers, product managers
    - Legal/Compliance: Avvocati, compliance officers

    Args:
        username_or_name: Username (@esempio) o nome del contatto
        category: Una delle categorie valide sopra elencate
        company_protocol: Nome azienda o protocollo (opzionale)
        notes: Note aggiuntive (opzionale)
    """
    global contacts_cache

    if not contacts_cache:
        return "❌ Nessun contatto in cache. Esegui prima telegram_get_all_contacts()"

    search_term = username_or_name.lower().replace('@', '')

    for c in contacts_cache:
        name = f"{c['first_name']} {c['last_name']}".lower()
        username = c['username'].lower().replace('@', '')

        if search_term in name or search_term in username:
            c['category'] = category
            c['company_protocol'] = company_protocol
            c['notes'] = notes

            full_name = f"{c['first_name']} {c['last_name']}".strip()
            return f"✅ {full_name} categorizzato come: {category}" + \
                   (f" | {company_protocol}" if company_protocol else "") + \
                   (f" | Note: {notes}" if notes else "")

    return f"❌ Contatto '{username_or_name}' non trovato"


@mcp.tool()
async def telegram_bulk_categorize(categorizations: str) -> str:
    """
    Categorizza più contatti in una volta sola.

    IMPORTANTE: Non usare mai "Other Crypto" o categorie generiche.
    Se non sai come categorizzare un contatto, omettilo dalla lista o usa categoria vuota "".
    I contatti senza categoria saranno esclusi dall'export Excel.

    Args:
        categorizations: JSON array con le categorizzazioni.
            Formato: [{"name": "...", "category": "...", "company": "...", "notes": "..."}, ...]

            Se category è "" (vuoto), il contatto verrà decategorizzato.
    """
    global contacts_cache

    if not contacts_cache:
        return "❌ Nessun contatto in cache. Esegui prima telegram_get_all_contacts()"

    try:
        items = json.loads(categorizations)
    except json.JSONDecodeError:
        return "❌ JSON non valido"

    results = []
    for item in items:
        search_term = item.get('name', '').lower().replace('@', '')
        category = item.get('category', '')  # Default vuoto, NON "Other"
        company = item.get('company', '')
        notes = item.get('notes', '')

        found = False
        for c in contacts_cache:
            name = f"{c['first_name']} {c['last_name']}".lower()
            username = c['username'].lower().replace('@', '')

            if search_term in name or search_term in username:
                c['category'] = category
                c['company_protocol'] = company
                c['notes'] = notes
                results.append(f"✅ {c['first_name']} → {category}")
                found = True
                break

        if not found:
            results.append(f"❌ {item.get('name')} non trovato")

    return "\n".join(results)


@mcp.tool()
async def telegram_export_to_excel(filename: str = "") -> str:
    """
    Esporta solo i contatti categorizzati in un file Excel.
    I contatti senza categoria vengono esclusi.

    Args:
        filename: Nome del file (opzionale, default: telegram_contacts_YYYYMMDD.xlsx)
    """
    global contacts_cache

    if not contacts_cache:
        return "❌ Nessun contatto in cache. Esegui prima telegram_get_all_contacts()"

    # Filtra solo i contatti con categoria valida (non vuota)
    categorized = [c for c in contacts_cache if c.get('category') and c['category'].strip()]

    if not categorized:
        return "❌ Nessun contatto categorizzato. Categorizza prima i contatti."

    if not filename:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"telegram_contacts_{timestamp}.xlsx"

    if not filename.endswith('.xlsx'):
        filename += '.xlsx'

    # Usa percorso assoluto nella cartella dello script
    filepath = os.path.join(SCRIPT_DIR, filename)

    df = pd.DataFrame([{
        'Nome': f"{c['first_name']} {c['last_name']}".strip(),
        'Username': c['username'],
        'Categoria': c['category'],
        'Azienda/Protocollo': c.get('company_protocol') or '',
        'Note': c.get('notes') or '',
        'Ultimo Contatto': c['last_message_date'],
        'Bio': c['bio'][:200] if c['bio'] else '',
        'Telegram ID': c['id']
    } for c in categorized])

    # Normalizza le categorie (rimuovi spazi extra attorno a /)
    df['Categoria'] = df['Categoria'].str.replace(' / ', '/', regex=False)
    df['Categoria'] = df['Categoria'].str.replace('/ ', '/', regex=False)
    df['Categoria'] = df['Categoria'].str.replace(' /', '/', regex=False)

    df = df.sort_values(['Categoria', 'Nome'])
    df.to_excel(filepath, index=False, engine='openpyxl')

    # Statistiche
    stats = df['Categoria'].value_counts().to_dict()
    excluded = len(contacts_cache) - len(categorized)

    output = f"✅ File salvato: {filepath}\n"
    output += f"📊 Contatti esportati: {len(df)}\n"
    output += f"🚫 Contatti esclusi (non categorizzati): {excluded}\n\n"
    output += "📈 Distribuzione categorie:\n"
    for cat, count in stats.items():
        output += f"  • {cat}: {count}\n"

    return output


@mcp.tool()
async def telegram_get_uncategorized() -> str:
    """
    Mostra tutti i contatti non ancora categorizzati.
    """
    global contacts_cache

    if not contacts_cache:
        return "❌ Nessun contatto in cache. Esegui prima telegram_get_all_contacts()"

    uncategorized = [c for c in contacts_cache if not c.get('category')]

    if not uncategorized:
        return "✅ Tutti i contatti sono stati categorizzati!"

    output = f"📋 {len(uncategorized)} contatti da categorizzare:\n\n"
    for i, c in enumerate(uncategorized, 1):
        name = f"{c['first_name']} {c['last_name']}".strip()
        output += f"{i}. {name} ({c['username']})\n"
        if c['bio']:
            output += f"   Bio: {c['bio'][:150]}\n"
        output += f"   Ultimo msg: {c['last_message_date']}\n\n"

    return output


@mcp.tool()
async def telegram_get_contact_details(username_or_name: str) -> str:
    """
    Mostra tutti i dettagli di un contatto specifico inclusi gli ultimi messaggi.
    Utile per capire chi è questa persona prima di categorizzarla.

    WORKFLOW CONSIGLIATO per categorizzare un contatto sconosciuto:
    1. Chiama questa funzione per vedere bio e messaggi
    2. Cerca indizi: nome azienda, ruolo, progetto menzionato
    3. Se trovi un'azienda/progetto, cerca online per capire cosa fa
    4. Categorizza in base a quello che scopri
    5. Se non ci sono abbastanza informazioni, lascia senza categoria

    Args:
        username_or_name: Username (@esempio) o nome del contatto
    """
    tg_client = get_client()
    if not tg_client.is_connected():
        await tg_client.connect()

    search_term = username_or_name.lower().replace('@', '')
    target = None

    dialogs = await tg_client.get_dialogs()
    for dialog in dialogs:
        if dialog.is_user:
            user = dialog.entity
            username = (user.username or '').lower()
            full_name = f"{user.first_name or ''} {user.last_name or ''}".lower().strip()

            if search_term in username or search_term in full_name:
                target = user
                break

    if not target:
        return f"❌ Contatto '{username_or_name}' non trovato"

    # Ottieni bio
    bio = ""
    try:
        from telethon.tl.functions.users import GetFullUserRequest
        full = await tg_client(GetFullUserRequest(target.id))
        bio = full.full_user.about or ""
    except:
        pass

    # Ottieni ultimi messaggi
    messages = []
    async for msg in tg_client.iter_messages(target.id, limit=15):
        if msg.text:
            sender = "Tu" if msg.out else target.first_name
            date = msg.date.strftime('%m/%d %H:%M') if msg.date else ''
            messages.append(f"[{date}] {sender}: {msg.text[:300]}")

    name = f"{target.first_name or ''} {target.last_name or ''}".strip()

    output = f"👤 DETTAGLI CONTATTO\n"
    output += f"{'='*40}\n"
    output += f"Nome: {name}\n"
    output += f"Username: @{target.username or 'N/A'}\n"
    output += f"ID: {target.id}\n"
    output += f"Bio: {bio or 'Nessuna bio'}\n\n"
    output += f"💬 ULTIMI MESSAGGI:\n"
    output += f"{'='*40}\n"
    output += "\n".join(messages) if messages else "Nessun messaggio"

    return output


@mcp.tool()
async def telegram_get_valid_categories() -> str:
    """
    Restituisce la lista delle categorie valide per la categorizzazione.
    Usa questa funzione se hai dubbi su quale categoria usare.
    """
    output = "📋 CATEGORIE VALIDE:\n\n"
    for cat in VALID_CATEGORIES:
        output += f"• {cat}\n"

    output += "\n⚠️ IMPORTANTE:\n"
    output += "- NON usare mai 'Other Crypto' o categorie generiche\n"
    output += "- Se non riesci a categorizzare, lascia senza categoria\n"
    output += "- Analizza la chat e fai ricerche online prima di arrenderti\n"

    return output


if __name__ == "__main__":
    mcp.run()
