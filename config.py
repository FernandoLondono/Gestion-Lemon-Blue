# config.py - Archivo central de credenciales

URL_BASE = "https://gvtscqpifytrqmfbpjie.supabase.co/rest/v1"
API_KEY = "sb_publishable_VEaRZxidtD90XTNI6buqYA_E08YS_nG"
#CORREO_REMITENTE = "fercholondo@gmail.com"
CORREO_REMITENTE = "variedadeslemon@gmail.com"
PASSWORD_APP ="yswb skla psdg segh"
#PASSWORD_APP ="susn eiee xzby turh"
# Ya dejamos los headers listos y armados para importarlos directamente
HEADERS = {
    "apikey": API_KEY,
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}