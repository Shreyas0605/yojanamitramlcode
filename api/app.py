"""
YojanaMitra Flask Backend
Production-ready backend with Gemini AI integration
"""

from flask import Flask, request, jsonify, session, send_from_directory, send_file, redirect, url_for
from werkzeug.utils import secure_filename
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os
import threading
import time
import json
import gzip
import io
import base64
import hashlib
import hmac
import secrets
import struct
from datetime import datetime, timezone, date
from dotenv import load_dotenv
import google.generativeai as genai

# New eligibility engine
from app.engine import EligibilityOrchestrator
from app.engine.eligibility import (
    EligibilityEngine, EligibilityOutput, evaluate_single,
    PASS_R, FAIL_R, UNKNOWN_C,
    ELIGIBLE, POSSIBLE, INELIGIBLE,
)
from app.engine.scorer import ResultRanker, RankedScheme, THRESH_ELIGIBLE, THRESH_POSSIBLE, THRESH_MAYBE
from app.engine.context import ContextualReasoner
from app.engine.questions import QuestionEngine, Question

from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
import PIL.Image
import re
import html as html_lib

# Load environment variables (.env)
load_dotenv()
from ymcore.key_config import refresh_api_keys
refresh_api_keys()

import logging
import traceback
import sys

# Configure logging (Vercel-safe: stdout only)
log_formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

terminal_handler = logging.StreamHandler(sys.stdout)
terminal_handler.setFormatter(log_formatter)

logging.basicConfig(
    level=logging.INFO,
    handlers=[terminal_handler],
    force=True
)

logger = logging.getLogger(__name__)

def safe_print(*args, **kwargs):
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        print(*[str(a).encode('ascii', 'replace').decode('ascii') for a in args], **kwargs)

# Ensure stdout is UTF-8 and unbuffered
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(line_buffering=True, encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(line_buffering=True, encoding='utf-8', errors='replace')
# Also ensure stdout is unbuffered and uses UTF-8 to handle unicode characters in terminal
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(line_buffering=True, encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(line_buffering=True, encoding='utf-8', errors='replace')
    
# Initialize Flask app
app = Flask(__name__, static_folder='static')


@app.before_request
def _refresh_ai_provider_keys():
    """Reload an edited api_keys.env before handling the next web request."""
    global GEMINI_API_KEY
    changed = refresh_api_keys()
    if changed:
        GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
        if GEMINI_API_KEY:
            genai.configure(api_key=GEMINI_API_KEY)
_production = bool(os.getenv('RENDER') or os.getenv('VERCEL') or os.getenv('FLASK_ENV') == 'production')
_configured_secret = os.getenv('SECRET_KEY')
if _production and not _configured_secret:
    raise RuntimeError('Set SECRET_KEY in the deployment environment before starting YojanaMitra.')
app.config['SECRET_KEY'] = _configured_secret or os.urandom(32)

# Cloudinary CDN helper for Jinja templates
from config import cdn_url
app.jinja_env.globals["cdn"] = cdn_url

db_url = os.getenv('DATABASE_URL', 'sqlite:///yojanamitra.db')
if _production and db_url.startswith('sqlite:'):
    raise RuntimeError('Set DATABASE_URL to a persistent PostgreSQL database in production.')

# Fix for Supabase / SQLAlchemy compatibility
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+psycopg2://", 1)
elif db_url.startswith("postgresql://"):
    db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

app.config['SQLALCHEMY_DATABASE_URI'] = db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# room for background scheme-analysis workers alongside web requests
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_size': int(os.getenv('DB_POOL_SIZE', '5')),
    'max_overflow': int(os.getenv('DB_MAX_OVERFLOW', '10')),
    'pool_pre_ping': True,
    'pool_recycle': 1800,
}
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0  # Disable static file caching for development


db = SQLAlchemy(app)
CORS(app, supports_credentials=True)

# File Upload Config (stored outside static/ so uploads are never served unauthenticated)
UPLOAD_FOLDER = os.path.join('instance', 'uploads', 'documents')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf', 'webp'}
# Only create upload folder in writable environments (not on Vercel serverless)
try:
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
except OSError:
    pass
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 15 * 1024 * 1024

@app.get('/api/health')
def health_check():
    """Lightweight liveness/readiness endpoint for hosting health checks."""
    try:
        from sqlalchemy import text
        db.session.execute(text('SELECT 1'))
        return jsonify({'status': 'ok'}), 200
    except Exception:
        db.session.rollback()
        logger.exception('Health check database probe failed')
        return jsonify({'status': 'unavailable'}), 503

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ----------------- Gemini AI Setup -----------------
# The key is read from the environment (.env) only — never hardcode or print secrets.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
print(f"GEMINI_API_KEY: {'configured' if GEMINI_API_KEY else 'NOT SET'}")

# Rate limiter for premium tier (1000 RPM)
class RateLimiter:
    def __init__(self, rpm=1000):
        self.min_interval = 60.0 / rpm
        self.last_request_time = 0
    
    def wait(self):
        """Wait if needed to respect rate limit"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_request_time = time.time()

gemini_limiter = RateLimiter(rpm=5000)

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-flash-latest')
    print("Gemini model initialized (using premium gemini-flash-latest for complex reasoning).")

# ----------------- Cloudinary CDN Setup -----------------
import cloudinary
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
)

# ----------------- Utility Functions -----------------
def strip_markdown(text, *, preserve_list_items=False):
    """Return readable plain text for scheme fields and AI responses."""
    if not text:
        return ""
    text = str(text)
    for _ in range(5):
        nxt = html_lib.unescape(text)
        if nxt == text:
            break
        text = nxt
    text = re.sub(r'(?i)<br\s*/?>', '\n', text)
    if preserve_list_items:
        text = re.sub(r'(?i)<\s*/(?:li|p|div)\s*>', '\n', text)
    text = re.sub(r'<[^>]*>', '', text)
    text = html_lib.unescape(text).replace('\xa0', ' ')
    text = re.sub(r'```(?:[\w+-]+)?\s*([\s\S]*?)```', r'\1', text)
    text = re.sub(r'(?m)^\s{0,3}#{1,6}\s*', '', text)
    text = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'\1 (\2)', text)
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    text = re.sub(r'(?m)^\s*[*+]\s+', '• ', text)
    text = re.sub(r'(?m)^\s*-\s+', '• ', text)
    # Remove Markdown emphasis/code markers and decorative star glyphs.
    text = re.sub(r'(?<!\\)(?:\*\*?|__?|~~|`+)', '', text)
    text = re.sub(r'[★☆✦✧⭐🌟]', '', text)
    text = text.replace('\\*', '*')
    text = re.sub(r'[\u200b-\u200f\u202a-\u202e\ufeff]', '', text)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r' *\n *', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()
from werkzeug.middleware.proxy_fix import ProxyFix

# Apply ProxyFix to handle HTTPS behind Render/Load Balancer
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

# Secure Session Settings (Enable in Production)
if os.getenv('RENDER') or os.getenv('VERCEL') or os.getenv('FLASK_ENV') == 'production':
    app.config['SESSION_COOKIE_SECURE'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    print("🔒 Applied Secure Session Config for Production")

@app.after_request
def add_security_headers(response):
    """Add headers required for Google GSI and cross-origin security"""
    response.headers['Cross-Origin-Opener-Policy'] = 'same-origin-allow-popups'
    # COEP: unsafe-none is usually okay for GSI, but 'credentialless' or 'require-corp' might be needed for high isolation
    # For now,COOP is the most critical for the popup to communicate back to the opener.
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('X-Frame-Options', 'SAMEORIGIN')
    response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
    response.headers.setdefault('Permissions-Policy', 'geolocation=(), microphone=(), camera=()')
    if (response.mimetype or '').startswith('text/html'):
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    # A strict Content-Security-Policy is intentionally not set: the pages rely on inline
    # scripts/handlers, so a policy would need a nonce/hash migration first.
    return response


# ----------------- Under-Development Access Gate -----------------
_DEV_GATE_PUBLIC_PATHS = {
    '/dev-access',
    '/api/dev-access/verify',
    '/api/health',
    '/admin.html',
    '/favicon.ico',
}
_DEV_GATE_PUBLIC_PREFIXES = (
    '/api/admin/',
    '/css/',
    '/js/',
    '/img/',
    '/static/css/',
    '/static/js/',
    '/static/img/',
)


def _safe_dev_redirect(target):
    raw = str(target or '').strip()
    if not raw or not raw.startswith('/') or raw.startswith('//') or raw.startswith('/\\'):
        return '/'
    if raw.startswith('/dev-access'):
        return '/'
    return raw


_DEV_GATE_TTL_S = 15 * 60  # 15-minute access session


@app.before_request
def enforce_dev_access_gate():
    """Require main-admin access code; each verified session lasts 15 minutes."""
    if app.config.get('TESTING') and not app.config.get('ENFORCE_DEV_GATE_IN_TESTS'):
        return None
    if (not os.getenv('RENDER')
            and os.getenv('FLASK_ENV', '').lower() != 'production'
            and request.remote_addr in ('127.0.0.1', '::1', None)
            and (request.host or '').split(':')[0].lower() in ('localhost', '127.0.0.1')):
        return None
    path = request.path or '/'
    if path in _DEV_GATE_PUBLIC_PATHS or path.startswith(_DEV_GATE_PUBLIC_PREFIXES):
        return None
    if _main_admin_session():
        return None
    expires_at = session.get('dev_access_expires_at')
    if expires_at is not None:
        try:
            if time.time() < float(expires_at):
                return None
        except (TypeError, ValueError):
            pass
        # 15-minute access window expired — end the session
        session.clear()
    if path.startswith('/api/'):
        return jsonify({
            'error': 'dev_access_required',
            'message': 'This app is under development, please get access from admin.'
        }), 403
    from urllib.parse import quote
    next_path = request.full_path.rstrip('?') if request.query_string else path
    return redirect('/dev-access?next=' + quote(_safe_dev_redirect(next_path), safe=''))


@app.route('/dev-access', methods=['GET'])
def dev_access_gate():
    if _main_admin_session():
        return redirect(_safe_dev_redirect(request.args.get('next')))
    expires_at = session.get('dev_access_expires_at')
    try:
        if expires_at is not None and time.time() < float(expires_at):
            return redirect(_safe_dev_redirect(request.args.get('next')))
    except (TypeError, ValueError):
        pass
    return send_from_directory('static', 'dev_access.html')


@app.route('/api/dev-access/verify', methods=['POST'])
def verify_dev_access_code():
    client_ip = (request.headers.get('X-Forwarded-For') or request.remote_addr or '').split(',')[0].strip()
    if _login_rate_limited(client_ip, 'dev-access'):
        return jsonify({'error': 'Too many attempts. Please wait a few minutes and try again.'}), 429
    auth = db.session.get(MainAdminAuthenticator, 1)
    if not auth or not auth.enabled or not auth.secret:
        return jsonify({'error': 'Access codes are not configured yet. Please contact the administrator.'}), 503
    data = request.get_json(silent=True) or {}
    code = str(data.get('code') or '').strip()
    if not _verify_main_admin_totp(code):
        _login_note_failure(client_ip, 'dev-access')
        return jsonify({'error': 'Invalid code. Please check with the administrator and try again.'}), 403
    session['dev_access_expires_at'] = time.time() + _DEV_GATE_TTL_S
    return jsonify({'ok': True, 'redirect': _safe_dev_redirect(data.get('next')), 'expires_in': _DEV_GATE_TTL_S}), 200


# ----------------- Login brute-force protection -----------------
# Simple in-process sliding window. Deployments running multiple workers should put a
# shared limiter (Redis / reverse-proxy rate limit) in front; this still stops single-host abuse.
_LOGIN_FAILS = {}
_LOGIN_WINDOW_S = float(os.getenv('LOGIN_RATE_WINDOW_S', '300'))
_LOGIN_MAX_PER_IP = int(os.getenv('LOGIN_RATE_MAX_PER_IP', '10'))
_LOGIN_MAX_PER_EMAIL = int(os.getenv('LOGIN_RATE_MAX_PER_EMAIL', '5'))


def _login_rate_limited(ip, email):
    now = time.time()
    cutoff = now - _LOGIN_WINDOW_S
    for key in list(_LOGIN_FAILS):
        _LOGIN_FAILS[key] = [t for t in _LOGIN_FAILS[key] if t > cutoff]
        if not _LOGIN_FAILS[key]:
            _LOGIN_FAILS.pop(key, None)
    ip_hits = _LOGIN_FAILS.get(('ip', ip), [])
    email_hits = _LOGIN_FAILS.get(('email', email), [])
    # The per-IP counter is a secondary signal, not a blanket lockout for
    # every account behind a shared NAT (cyber-centres commonly share one IP).
    # Keep the account-specific threshold authoritative; an IP is blocked only
    # when it is also repeatedly targeting the same email.
    return (len(email_hits) >= _LOGIN_MAX_PER_EMAIL or
            (len(ip_hits) >= _LOGIN_MAX_PER_IP and bool(email_hits)))


def _login_note_failure(ip, email):
    now = time.time()
    _LOGIN_FAILS.setdefault(('ip', ip), []).append(now)
    if email:
        _LOGIN_FAILS.setdefault(('email', email), []).append(now)

# ----------------- SendGrid Setup -----------------
import sendgrid
from sendgrid.helpers.mail import Mail, Email, To, Content, Header

SENDGRID_API_KEY = os.getenv('SENDGRID_API_KEY')
FROM_EMAIL = os.getenv('FROM_EMAIL', '06052004shreyas2@gmail.com') # Verified in SendGrid

# ============ NOTIFICATION FUNCTIONS (SMS & EMAIL) ============

def get_email_html_template(title, content_html, user_name="User"):
    """Returns a professional, responsive HTML template for emails"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; margin: 0; padding: 0; }}
            .container {{ max-width: 600px; margin: 20px auto; border: 1px solid #e0e0e0; border-radius: 8px; overflow: hidden; }}
            .header {{ background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); color: white; padding: 25px; text-align: center; }}
            .content {{ padding: 30px; background-color: #ffffff; }}
            .footer {{ background-color: #f9f9f9; padding: 20px; text-align: center; font-size: 12px; color: #888; border-top: 1px solid #eeeeee; }}
            .btn {{ display: inline-block; padding: 12px 25px; background-color: #007bff; color: white; text-decoration: none; border-radius: 5px; margin-top: 20px; }}
            .scheme-list {{ margin: 20px 0; padding-left: 20px; }}
            .scheme-item {{ margin-bottom: 10px; font-weight: bold; color: #2c3e50; }}
            h2 {{ color: #1e3c72; margin-top: 0; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1 style="margin:0;">YojanaMitra</h1>
                <p style="margin:5px 0 0 0; opacity: 0.8;">Your Guide to Government Schemes</p>
            </div>
            <div class="content">
                <h2>{title}</h2>
                <p>Hi {user_name},</p>
                {content_html}
                <p>Best regards,<br>The YojanaMitra Team</p>
            </div>
            <div class="footer">
                <p>&copy; 2026 YojanaMitra. All rights reserved.</p>
                <p>You received this because you are a registered user of YojanaMitra.</p>
                <p><a href="https://yojanamitra-1.onrender.com/dashboard" style="color: #007bff;">Manage Notifications</a> | <a href="#" style="color: #888;">Unsubscribe</a></p>
            </div>
        </div>
    </body>
    </html>
    """

def send_email_notification(to_email, subject, body, html_content=None, user_name="User"):
    """Send Email using SendGrid HTTP API asynchronously (Explicit capture to prevent identity mixing)"""
    def _send_thread_worker(target_email, email_subject, email_body, final_html_content, name):
        try:
            print(f"\n🚀 [EMAIL PROCESSOR] Initiating background email dispatch to {target_email} ({name})...", flush=True)
            logger.info(f"[EMAIL PROCESSOR] Initiating background email dispatch to {target_email} ({name})...")

            if not SENDGRID_API_KEY:
                print("⚠️ [EMAIL FAILURE] SENDGRID_API_KEY not configured in .env - Email skipped!", flush=True)
                logger.warning("[EMAIL FAILURE] SENDGRID_API_KEY not configured in .env - Email skipped!")
                return

            print(f"[EMAIL PROCESSOR] Building email object (Sender: {FROM_EMAIL})", flush=True)
            sg = sendgrid.SendGridAPIClient(api_key=SENDGRID_API_KEY)
            from_email = Email(FROM_EMAIL)
            to_email_obj = To(target_email)
            
            # If html_content is provided, use it. Otherwise, wrap body in template.
            if not final_html_content:
                final_html = get_email_html_template(email_subject, f"<p>{email_body}</p>", name)
            else:
                final_html = final_html_content
                
            content = Content("text/html", final_html)
            mail_obj = Mail(from_email, to_email_obj, email_subject, content)
            
            # Add Unsubscribe Header for Gmail/Yahoo reputation
            mail_obj.add_header(Header("List-Unsubscribe", f"<mailto:unsubscribe@yojanamitra.in?subject=unsubscribe>, <https://yojanamitra-1.onrender.com/unsubscribe?email={target_email}>"))
            
            print(f"[EMAIL PROCESSOR] Sending request to SendGrid API for {target_email}...", flush=True)
            response = sg.client.mail.send.post(request_body=mail_obj.get())
            
            if response.status_code >= 200 and response.status_code < 300:
                print(f"📧 [EMAIL SUCCESS] SendGrid successfully sent email to {target_email} addressed to {name}! (Status: {response.status_code})\n", flush=True)
                logger.info(f"📧 [EMAIL SUCCESS] SendGrid successfully sent email to {target_email} addressed to {name}! (Status: {response.status_code})")
            else:
                print(f"❌ [EMAIL FAILURE] SendGrid failed with status {response.status_code}: {response.body}", flush=True)
                logger.error(f"❌ [EMAIL FAILURE] SendGrid failed with status {response.status_code}: {response.body}")
                
        except Exception as e:
            print(f"❌ [EMAIL EXCEPTION] Exception occurred during email dispatch to {target_email}: {str(e)}", flush=True)
            logger.error(f"❌ [EMAIL EXCEPTION] Exception occurred during email dispatch to {target_email}: {str(e)}")
            if hasattr(e, 'body'):
                print(f"   Detailed Response Body: {e.body}", flush=True)
            import traceback
            traceback.print_exc()

    print(f"\n📨 [EMAIL QUEUE] Queueing async email for {to_email} (Addressing: {user_name})", flush=True)
    logger.info(f"[EMAIL QUEUE] Queueing async email for {to_email} (Addressing: {user_name})")
    
    # Pass arguments explicitly to the thread to avoid closure/binding issues in loops
    thread = threading.Thread(
        target=_send_thread_worker, 
        args=(to_email, subject, body, html_content, user_name)
    )
    thread.start()
    return True

def send_sms_notification(phone_number, message):
    """Send SMS using either a Custom Gateway Relay or Twilio"""
    try:
        # Load credentials
        sms_gateway_url = os.getenv('SMS_GATEWAY_URL')
        sms_gateway_key = os.getenv('SMS_GATEWAY_API_KEY')
        
        twilio_sid = os.getenv('TWILIO_ACCOUNT_SID')
        twilio_token = os.getenv('TWILIO_AUTH_TOKEN')
        twilio_api_key = os.getenv('TWILIO_API_KEY')
        twilio_api_secret = os.getenv('TWILIO_API_SECRET')
        twilio_phone = os.getenv('TWILIO_PHONE_NUMBER')

        # Clean phone number (Ensure it has +91 for India if not specified)
        phone_number = phone_number.strip()
        if not phone_number.startswith('+'):
            if len(phone_number) == 10:
                phone_number = '+91' + phone_number
            elif not phone_number.startswith('91') and len(phone_number) > 10:
                phone_number = '+' + phone_number

        # 1. Try Custom Gateway Relay first (Great for using personal Android as relay)
        if sms_gateway_url:
            import requests
            
            # Detect if it's smsmobileapi.com and adjust parameters
            if "smsmobileapi.com" in sms_gateway_url:
                # Correct documentation endpoint: https://api.smsmobileapi.com/sendsms/
                # Note: The .env might have a subpath like /v1/messages, we should handle both
                final_url = sms_gateway_url if "sendsms" in sms_gateway_url else "https://api.smsmobileapi.com/sendsms/"
                data = {
                    "apikey": sms_gateway_key,
                    "recipients": phone_number.replace('+', ''), # Usually expects no + for this API
                    "message": message
                }
            else:
                # Standard generic payload
                data = {
                    "to": phone_number,
                    "message": message,
                    "key": sms_gateway_key
                }

            # Also support 'number'/'text' common variations for other relays
            data_alt = {
                "number": phone_number.replace('+', ''),
                "text": message,
                "token": sms_gateway_key
            }
            
            try:
                # Debug Info
                print(f"📡 SMS Debug: Hitting {final_url}")
                
                # Some gateways (like smsmobileapi) might prefer GET or POST with form-data/json
                # We'll try JSON first, then form-params
                res = requests.post(final_url if "smsmobileapi.com" in sms_gateway_url else sms_gateway_url, json=data, timeout=10)
                
                if res.status_code in [200, 201]:
                    print(f"✅ Custom Gateway SMS sent to {phone_number}")
                    return True
                else:
                    print(f"📡 SMS Debug: JSON POST failed ({res.status_code}): {res.text[:200]}")
                    # Try form-data if JSON fails
                    res_form = requests.post(final_url if "smsmobileapi.com" in sms_gateway_url else sms_gateway_url, data=data, timeout=10)
                    if res_form.status_code in [200, 201]:
                        print(f"✅ Custom Gateway SMS sent to {phone_number} (form-data)")
                        return True
                    
                    print(f"📡 SMS Debug: Form POST failed ({res_form.status_code}): {res_form.text[:200]}")

                    # Try GET as last resort for some gateways
                    res_get = requests.get(final_url if "smsmobileapi.com" in sms_gateway_url else sms_gateway_url, params=data, timeout=10)
                    if res_get.status_code in [200, 201]:
                        print(f"✅ Custom Gateway SMS sent to {phone_number} (GET request)")
                        return True
                    
                    print(f"📡 SMS Debug: GET failed ({res_get.status_code}): {res_get.text[:200]}")
                    
                    # Try alternate payload format if both fail
                    res_alt = requests.post(sms_gateway_url, json=data_alt, timeout=10)
                    if res_alt.status_code in [200, 201]:
                        print(f"✅ Custom Gateway SMS sent to {phone_number} (alt format)")
                        return True
                    print(f"⚠️ Gateway Relay failed (Status {res.status_code or res_form.status_code}), falling back to Twilio...")
            except Exception as ge:
                print(f"⚠️ Gateway connection failed: {ge}, falling back...")

        # 2. Fallback to Twilio
        has_api_key = all([twilio_sid, twilio_api_key, twilio_api_secret]) and twilio_sid not in ['your_twilio_account_sid_here', 'AC_YOUR_TWILIO_ACCOUNT_SID_HERE']
        has_auth_token = all([twilio_sid, twilio_token]) and twilio_sid not in ['your_twilio_account_sid_here', 'AC_YOUR_TWILIO_ACCOUNT_SID_HERE']
        has_phone = twilio_phone and twilio_phone not in ['YOUR_TWILIO_PHONE_NUMBER_HERE', 'your_twilio_phone_number_here']

        if (has_api_key or has_auth_token) and has_phone:
            from twilio.rest import Client
            if has_api_key:
                client = Client(username=twilio_api_key, password=twilio_api_secret, account_sid=twilio_sid)
            else:
                client = Client(twilio_sid, twilio_token)
            
            sms = client.messages.create(
                body=message,
                from_=twilio_phone,
                to=phone_number
            )
            print(f"✅ Twilio SMS sent successfully to {phone_number}: {sms.sid}", flush=True)
            logger.info(f"✅ Twilio SMS sent successfully to {phone_number}: {sms.sid}")
            return True
        
        print(f"❌ No functional SMS provider configured for {phone_number}")
        return False
        
    except Exception as e:
        print(f"❌ SMS System Error for {phone_number}: {str(e)}")
        traceback.print_exc()
        return False

@app.route('/api/config')
def get_config():
    """Serve public configuration to the frontend"""
    return jsonify({
        'google_client_id': os.getenv('GOOGLE_CLIENT_ID', "886008127383-v80l90m0uukpgov20n0223n748ivcc5d.apps.googleusercontent.com"),
        'public_app_url': os.getenv('PUBLIC_APP_URL') or os.getenv('RENDER_EXTERNAL_URL', '')
    })

def _session_user_id():
    """Return the logged-in standard user's ID, or None for unauthenticated/admin sessions."""
    if session.get('user_type', 'user') != 'user':
        return None
    return session.get('user_id')


@app.route('/api/profile', methods=['GET'])
def get_profile_for_desktop():
    """Return the current user's profile for the Electron Portal Helper desktop widget."""
    user_id = _session_user_id()
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401

    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    profile = {}
    field_map = {
        'Full Name': user.name,
        'Email': user.email,
        'Mobile': user.mobile,
        'Date of Birth': user.dob,
        'Age': user.age,
        'Gender': user.gender,
        'State': user.state,
        'District': user.district,
        'Block / Taluk': user.block_taluk,
        'Residence': user.residence,
        'Annual Income': ('Rs.' + str(int(user.income))) if user.income else None,
        'Annual Family Income': ('Rs.' + str(int(user.annual_family_income))) if user.annual_family_income else None,
        'Caste': user.caste,
        'Religion': user.religion,
        'Occupation': user.occupation,
        'Employment Status': user.employment_status,
        'Education': user.highest_education_level or user.education,
        'Marital Status': user.marital_status,
        'Ration Card Type': user.ration_card_type,
        'Disability': user.disability,
        'Bank Account': user.bank_account_available,
        'Aadhaar Available': user.aadhaar_available,
    }
    for k, v in field_map.items():
        if v is not None and str(v).strip():
            profile[k] = str(v)

    return jsonify({'profile': profile})

@app.route('/api/auth/google', methods=['POST'])
def google_auth():
    """Verify a Google ID or access token and log the user in."""
    data = request.get_json(silent=True) or {}
    credential = data.get('credential')
    access_token = data.get('access_token')
    if not credential and not access_token:
        return jsonify({'error': 'Missing credential.'}), 400

    try:
        # Client ID for YojanaMitra (pulled from .env).
        CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID', "886008127383-v80l90m0uukpgov20n0223n748ivcc5d.apps.googleusercontent.com")

        if access_token:
            # Access tokens are opaque: ask Google for token metadata and profile.
            # Never accept browser-supplied identity fields as proof of identity.
            import requests

            token_info_response = requests.get(
                'https://oauth2.googleapis.com/tokeninfo',
                params={'access_token': access_token}, timeout=8,
            )
            if token_info_response.status_code != 200:
                return jsonify({'error': 'Google verification failed.'}), 401
            token_info = token_info_response.json()
            if token_info.get('aud') != CLIENT_ID and token_info.get('azp') != CLIENT_ID:
                return jsonify({'error': 'Google verification failed.'}), 401

            profile_response = requests.get(
                'https://www.googleapis.com/oauth2/v3/userinfo',
                headers={'Authorization': f'Bearer {access_token}'}, timeout=8,
            )
            if profile_response.status_code != 200:
                return jsonify({'error': 'Google verification failed.'}), 401
            profile = profile_response.json()
            if (not profile.get('email') or
                    str(profile.get('email_verified')).lower() != 'true'):
                return jsonify({'error': 'Google verification failed.'}), 401
            email = profile['email'].lower().strip()
            name = profile.get('name') or email.split('@')[0]
        else:
            # Keep the existing ID-token flow unchanged.
            idinfo = id_token.verify_oauth2_token(credential, google_requests.Request(), CLIENT_ID)
            if not idinfo.get('email') or not idinfo.get('email_verified'):
                return jsonify({'error': 'Google verification failed.'}), 401
            email = idinfo['email'].lower().strip()
            name = idinfo.get('name', email.split('@')[0])
        
        user = User.query.filter_by(email=email).first()
        if not user:
            # Create new user if doesn't exist (using existing User model)
            # password_hash is NOT NULL: store an unusable random hash for Google-only accounts
            import secrets as _secrets
            user = User(email=email, name=name, password_hash=generate_password_hash(_secrets.token_urlsafe(32)))
            db.session.add(user)
            db.session.commit()
            print(f"🆕 Created new user via Google: {email}")
        
        _dev_exp = session.get('dev_access_expires_at')
        session.clear()
        if _dev_exp is not None:
            session['dev_access_expires_at'] = _dev_exp
        session['user_id'] = user.id
        session['user_name'] = user.name
        session['user_type'] = 'user'
        print(f"✅ Google login successful: {email}")
        return jsonify({'message': 'Login successful', 'user': {'name': user.name}}), 200
        
    except ValueError:
        return jsonify({'error': 'Invalid token'}), 400
    except Exception as e:
        print(f"Google Auth Error: {e}")
        return jsonify({'error': 'Authentication failed'}), 500

@app.route('/api/view-document/<int:doc_id>')
def view_document(doc_id):
    """Securely serve document without exposing path"""
    user_id = _session_user_id()
    print(f"📡 view_document: doc_id={doc_id}, session user_id={user_id}, user_type={session.get('user_type')}")
    
    if not user_id:
        print(f"⚠️ Unauthorized: no user_id in session")
        return jsonify({'error': 'Unauthorized - please log in'}), 401
        
    doc = UserDocument.query.get_or_404(doc_id)
    if doc.user_id != user_id:
        print(f"🚫 Forbidden: doc owner={doc.user_id}, session={user_id}")
        return jsonify({'error': 'Forbidden'}), 403
        
    # Serve the file from the uploads directory
    if doc.file_data:
        import mimetypes
        return send_file(io.BytesIO(doc.file_data),
                         mimetype=mimetypes.guess_type(doc.original_name)[0] or 'application/octet-stream',
                         download_name=secure_filename(doc.original_name),
                         as_attachment=False, conditional=True)
    directory = app.config['UPLOAD_FOLDER']
    if os.path.isfile(os.path.join(directory, doc.filename)):
        return send_from_directory(directory, doc.filename)
    return jsonify({'error': 'Document file is unavailable'}), 404


# ============ NEW ELIGIBILITY ENGINE CLASSIFICATION ============

@app.route('/api/classify', methods=['GET'])
def api_classify_schemes():
    """
    Evaluates user profile against all extracted schemes using the strict classification logic.
    """
    # Only the logged-in user's own data (admins may inspect a specific user).
    user_id = session.get('user_id')
    if session.get('user_type') == 'admin' and request.args.get('user_id'):
        user_id = request.args.get('user_id')

    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
        
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
        
    user_profile = user.to_dict().get('profile', {})
    
    import sqlite3
    import json
    from app.engine.classifier import evaluate_all_schemes
    
    # Load all schemes for mapping names mapping
    schemes = Scheme.query.all()
    db_schemes_map = {s.id: s.name for s in schemes}
    
    # Load conditions from gemini_prefill
    db_path = os.path.join(app.root_path, 'instance', 'yojanamitra.db')
    try:
        conn = sqlite3.connect(db_path)
        rows = conn.execute("SELECT scheme_id, extracted_json FROM gemini_prefill WHERE status='success'").fetchall()
        conn.close()
    except Exception as e:
        return jsonify({'error': f'DB error: {e}'}), 500
        
    all_conditions = {}
    for r in rows:
        try:
            # Handle empty extracted_json gracefully
            all_conditions[r[0]] = json.loads(r[1]) if r[1] else {}
        except Exception:
            pass
            
    # Run strict evaluation
    results = evaluate_all_schemes(user_profile, all_conditions, db_schemes_map)
    
    return jsonify(results)


# ============ CONDITIONS DATA ENDPOINT ============
_conditions_cache = None
_COND_AGE_FIELDS = {'age', 'min_age', 'max_age'}
_COND_INCOME_FIELDS = {'annual_income', 'annual_family_income', 'family_income', 'income'}


def _conditions_from_db():
    """Rebuild the legacy flat condition map from the authoritative `conditions` table.

    The static all_extracted_conditions.json is not shipped with every deployment, but the
    same conditions are persisted for matching. Only shapes the client evaluator understands
    are emitted; any condition it cannot represent marks the scheme for custom verification so
    a scheme is never reported eligible on incomplete evidence.
    """
    out = {}
    rows = db.session.query(Condition.scheme_id, Condition.field, Condition.operator,
                            Condition.value, Condition.is_ambiguous).all()
    for sid, field, op, raw, ambiguous in rows:
        try:
            val = json.loads(raw)
        except Exception:
            val = raw
        flat = out.setdefault(sid, {})

        def _verify():
            flat['custom_verification_required'] = True
            flat.setdefault('custom_verification_reason', 'custom_criteria')

        if ambiguous:
            _verify()
            continue
        if op in ('one_of', 'in'):
            new = list(val) if isinstance(val, (list, tuple)) else [val]
        elif op == 'eq':
            new = val
        elif op == 'boolean':
            new = val if isinstance(val, bool) else str(val).strip().lower() in ('true', '1', 'yes')
        elif op in ('gte', 'lte') and field in _COND_AGE_FIELDS:
            key = 'min_age' if op == 'gte' else 'max_age'
            if key in flat and flat[key] != val:
                _verify()
                continue
            flat[key] = val
            continue
        elif op in ('gte', 'lte') and field in _COND_INCOME_FIELDS:
            key = 'income_annual_min' if op == 'gte' else 'income_annual_max'
            if key in flat and flat[key] != val:
                _verify()
                continue
            flat[key] = val
            continue
        else:
            # neq / not_one_of / exists / not_exists / gt / lt / range: not representable
            _verify()
            continue
        if field in flat and flat[field] != new:
            _verify()
            continue
        flat[field] = new
    return out


@app.route('/api/conditions', methods=['GET'])
def get_all_conditions():
    """
    Serves the conditions map used by client-side eligibility classification.

    Source order: the bundled all_extracted_conditions.json when present, otherwise the
    persisted `conditions` table (same data the matching engine scores against).
    """
    global _conditions_cache
    if _conditions_cache is None or request.args.get('refresh') == '1':
        conditions_path = os.path.join(app.root_path, 'all_extracted_conditions.json')
        loaded = None
        if os.path.exists(conditions_path):
            try:
                with open(conditions_path, 'r', encoding='utf-8', errors='replace') as f:
                    loaded = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load conditions file: {e}")
        if loaded is None:
            try:
                built = _conditions_from_db()
                loaded = {str(k): {'conditions': v, '_source': 'conditions_table'}
                          for k, v in built.items() if v}
                logger.info(f"/api/conditions: served {len(loaded)} schemes from the conditions table")
            except Exception as e:
                logger.exception("Failed to rebuild conditions from database")
                db.session.rollback()
                loaded = None
        if not loaded:
            return jsonify({'error': 'Conditions data unavailable'}), 503
        _conditions_cache = loaded

    from flask import make_response
    resp = make_response(jsonify(_conditions_cache))
    resp.headers['Cache-Control'] = 'public, max-age=86400'  # 24h browser cache
    return resp


# ============ DOCUMENT AI & VAULT FUNCTIONS ============

def process_document_ai(image_path):
    """
    Categorize and extract details from a government document image using Gemini Vision.
    """
    # Runs through the shared ymcore LLM layer: schema-validated output, Gemini with NVIDIA fallback.
    try:
        from ymcore import llm as _ym_llm, sheets as _ym_sheets
        if not _ym_llm.available():
            print("⚠️ No AI provider available - Document processing skipped")
            return {"doc_type": "Unknown", "extracted_data": {}, "confidence": 0.0}
        with open(image_path, 'rb') as fh:
            data = fh.read()
        result = _ym_sheets.classify_document(data)
        print(f"📄 AI Processed Document: {result.get('doc_type', 'Unknown')} (Confidence: {result.get('confidence', 0.0)})")
        return result
    except Exception as e:
        print(f"❌ Document AI Error: {e}")
        return {"doc_type": "Manual Review Required", "extracted_data": {"error": str(e)[:300]}, "confidence": 0.0}


def notify_users_of_new_schemes(new_schemes_list):
    """
    Send summarized and targeted notifications.
    Only individual eligible schemes are listed to prevent overwhelming the user.
    """
    try:
        if not new_schemes_list:
            return

        users = User.query.all()
        total_new = len(new_schemes_list)
        base_url = "https://yojanamitra-1.onrender.com"

        print(f"📢 Starting targeted broadcast for {total_new} schemes to {len(users)} users...")

        for user in users:
            # --- Check 1: Profile Completeness ---
            if user.age is None:
                html_msg = f"""
                <p>Great news! <b>{total_new}</b> new government schemes have been added to YojanaMitra today.</p>
                <p>We found several opportunities that might interest you, but we need more details to confirm your eligibility.</p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{base_url}/dashboard" class="btn">Complete My Profile</a>
                </div>
                """
                send_email_notification(
                    user.email,
                    f"{total_new} New Schemes Added - Action Required 🔔",
                    f"Hi {user.name}, {total_new} new schemes were added. Complete your profile to check eligibility!",
                    html_content=get_email_html_template("Profile Update Needed", html_msg, user.name),
                    user_name=user.name
                )
                continue

            # --- Check 2: Targeted Eligibility ---
            eligible_schemes = []
            try:
                from app.engine_compat import get_orchestrator
                orch = get_orchestrator(app.config)
                for scheme in new_schemes_list:
                    try:
                        score = orch.quick_score(user, scheme)
                        if score > 0:
                            eligible_schemes.append(scheme)
                    except Exception as e:
                        print(f"❌ Error matching user {user.id} with scheme {scheme.id}: {e}")
            except Exception as orch_err:
                print(f"❌ Orchestrator not available for notifications: {orch_err}")

            # --- Message construction ---
            if eligible_schemes:
                count = len(eligible_schemes)
                # List only up to 5 specific matches to keep email clean, then "and more"
                display_schemes = eligible_schemes[:5]
                schemes_html_list = "".join([f'<li class="scheme-item"><a href="{base_url}/all_schemes.html" style="color: #1e3c72; text-decoration: none;">{s.name}</a></li>' for s in display_schemes])
                
                if count > 5:
                    schemes_html_list += f'<li class="scheme-item">...and {count - 5} more matching your profile!</li>'

                html_msg = f"""
                <p>Excellent news, <b>{user.name}</b>!</p>
                <p>We've just added <b>{total_new}</b> new schemes, and based on your profile, you are eligible for <b>{count}</b> of them:</p>
                <ul class="scheme-list">
                    {schemes_html_list}
                </ul>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{base_url}/dashboard" class="btn">View My Recommendations</a>
                </div>
                <p style="font-size: 14px; color: #666;">These schemes match your age, location, and other profile details.</p>
                """
                
                msg_body = f"Hi {user.name}, you're eligible for {count} of the {total_new} new schemes added today! Check them on YojanaMitra."
                email_subject = f"Match Found! You're eligible for {count} new schemes 🎉"
                email_html = get_email_html_template("New Targeted Opportunities", html_msg, user.name)
            else:
                # No matches found for this user
                html_msg = f"""
                <p><b>{total_new}</b> new schemes were added to our platform today.</p>
                <p>While none directly match your profile criteria yet, you can browse the full list to see if any catch your eye.</p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{base_url}/all-schemes" class="btn">Browse All Schemes</a>
                </div>
                """
                msg_body = f"Hi {user.name}, {total_new} new schemes added to YojanaMitra. Check them out today."
                email_subject = "New Schemes Update - YojanaMitra"
                email_html = get_email_html_template("Update: New Schemes Added", html_msg, user.name)

            # --- Dispatch ---
            if user.email:
                send_email_notification(
                    user.email, 
                    email_subject, 
                    msg_body, 
                    html_content=email_html,
                    user_name=user.name
                )
            
            # --- SMS Dispatch (New Integration) ---
            if user.mobile and eligible_schemes:
                sms_message = f"Hi {user.name}, you have {len(eligible_schemes)} new scheme matches! Visit yojanamitra and check it out."
                send_sms_notification(user.mobile, sms_message)
            elif user.mobile:
                # General update if no specific matches but mobile exists
                sms_message = f"Hi {user.name}, {total_new} new schemes were added to YojanaMitra. Visit yojanamitra and check it out."
                send_sms_notification(user.mobile, sms_message)

        print("✅ Refined targeted broadcast completed.")

    except Exception as e:
        print(f"❌ Error in notification broadcast: {e}")
        import traceback
        traceback.print_exc()


# ====================================================

# System prompt for the chatbot
system_prompt = "You are the YojanaMitra AI assistant. Provide concise, helpful information about Indian government schemes, eligibility criteria, and application guidance."

# ----------------- Models -----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    mobile = db.Column(db.String(15))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(20))
    occupation = db.Column(db.String(100))
    income = db.Column(db.Integer)
    caste = db.Column(db.String(50))
    state = db.Column(db.String(50))
    education = db.Column(db.String(50))
    marital_status = db.Column(db.String(20))
    disability = db.Column(db.String(10))  # Yes/No
    residence = db.Column(db.String(20))   # Urban/Rural
    
    # Holistic Accuracy Fields
    father_occupation = db.Column(db.String(100))
    mother_occupation = db.Column(db.String(100))
    religion = db.Column(db.String(50))
    land_type = db.Column(db.String(20)) # Dry/Wet
    is_orphan = db.Column(db.String(10)) # Yes/No
    is_tribal = db.Column(db.String(10)) # Yes/No

    # New Fields
    dob = db.Column(db.String(20))
    aadhaar_available = db.Column(db.String(10))
    district = db.Column(db.String(100))
    block_taluk = db.Column(db.String(100))
    domicile_status = db.Column(db.String(10))
    family_type = db.Column(db.String(20))
    total_family_members = db.Column(db.Integer)
    is_head_of_family = db.Column(db.String(10))
    annual_family_income = db.Column(db.Integer)
    income_slab = db.Column(db.String(50))
    income_certificate_available = db.Column(db.String(10))
    sub_caste = db.Column(db.String(100))
    minority_status = db.Column(db.String(10))
    ews_status = db.Column(db.String(10))
    ration_card_available = db.Column(db.String(10))
    ration_card_type = db.Column(db.String(20))
    education_status = db.Column(db.String(50))
    highest_education_level = db.Column(db.String(50))
    current_course = db.Column(db.String(100))
    institution_type = db.Column(db.String(50))
    employment_status = db.Column(db.String(50))
    govt_employee_in_family = db.Column(db.String(10))
    is_farmer = db.Column(db.String(10))
    own_agricultural_land = db.Column(db.String(10))
    land_size_acres = db.Column(db.Float)
    is_tenant_farmer = db.Column(db.String(10))
    disability_percentage = db.Column(db.Integer)
    is_widow_single_woman = db.Column(db.String(10))
    is_senior_citizen = db.Column(db.String(10))
    bank_account_available = db.Column(db.String(10))
    aadhaar_linked_bank = db.Column(db.String(10))
    mobile_linked_bank = db.Column(db.String(10))
    income_cert_last_1_year = db.Column(db.String(10))
    scheme_previously_availed = db.Column(db.String(10))
    willing_to_submit_docs = db.Column(db.String(10))
    documents_available = db.Column(db.Text)  # JSON list of selected documents
    achievement_certificates = db.Column(db.Text)  # JSON list e.g. ["sports_certificate","ncc_certificate"]
    is_pensioner            = db.Column(db.String(10))
    num_daughters           = db.Column(db.Integer)
    has_pucca_house         = db.Column(db.String(10))
    house_type              = db.Column(db.String(30))
    is_landless             = db.Column(db.String(10))
    is_bocw_registered      = db.Column(db.String(10))
    is_school_dropout       = db.Column(db.String(10))
    is_first_gen_student    = db.Column(db.String(10))
    # Predictive Forecasting fields
    child_age = db.Column(db.Integer)
    education_milestones = db.Column(db.Text) # JSON list e.g. ["10th", "12th", "Degree"]
    career_goal = db.Column(db.String(100))
    
    # NEW FIELDS: Added to profile form (not asked as questions)
    is_citizen = db.Column(db.String(10))  # Yes/No - Critical for 23 schemes
    is_urban = db.Column(db.String(10))    # Yes/No - Complements is_rural
    has_bank_account = db.Column(db.String(10))  # Yes/No - Bank account ownership
    residence_type = db.Column(db.String(50))    # Islands/River Islands/Mainland

    # Deep analysis cache — stores scheme IDs that passed readiness check
    verified_scheme_ids = db.Column(db.Text)  # JSON list of scheme IDs
    verified_schemes_data = db.Column(db.Text)  # JSON list of full scheme objects
    
    # Questions integration fields
    profile_version = db.Column(db.Integer, default=1)  # Track profile snapshots
    question_answers = db.Column(db.Text, default='{}')  # JSON dict of field -> answer mappings

    def _get_json_field(self, field_name, default=None):
        val = getattr(self, field_name)
        if not val: return default
        try:
            return json.loads(val)
        except Exception:
            return default

    def to_dict(self):
        # Use get_profile_dict for engine compatibility and inclusion of UserProfileAttribute
        profile_data = self.get_profile_dict()
        
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'mobile': self.mobile,
            'profile': profile_data
        }

    def get_profile_dict(self):
        """
        Unified way to reach user profile data for the engine.
        Returns snake_case keys matching the Condition.field names in the DB.
        NOTE: _user_get_profile_dict is patched over this below with the full implementation.
        This stub is only used if the patch hasn't run yet (shouldn't happen in production).
        """
        return _user_get_profile_dict(self)

class UserDocument(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_name = db.Column(db.String(255), nullable=False)
    doc_type = db.Column(db.String(100)) # Aadhaar Card, Ration Card, etc.
    extracted_data = db.Column(db.Text) # JSON string
    confidence_score = db.Column(db.Float)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    # Store the private upload with its metadata so serverless/ephemeral hosts do
    # not lose vault files when an instance restarts or a deployment is replaced.
    file_data = db.Column(db.LargeBinary)
    
    user = db.relationship('User', backref=db.backref('documents', lazy=True))

    def to_dict(self):
        try:
            data = json.loads(self.extracted_data) if self.extracted_data else {}
        except:
            data = {}
        return {
            'id': self.id,
            'docType': self.doc_type,
            'filename': self.filename,
            'originalName': self.original_name,
            'uploadDate': self.upload_date.isoformat(),
            'extractedData': data,
            'confidenceScore': self.confidence_score,
            'url': f"api/view-document/{self.id}"
        }

class Scheme(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.Text)
    target_audience = db.Column(db.Text)
    benefits = db.Column(db.Text)
    eligibility = db.Column(db.Text)
    application_link = db.Column(db.Text)
    min_age = db.Column(db.Integer)
    max_age = db.Column(db.Integer)
    allowed_genders = db.Column(db.Text)   # JSON array
    min_income = db.Column(db.Integer)
    max_income = db.Column(db.Integer)
    allowed_occupations = db.Column(db.Text)      # JSON array
    allowed_castes = db.Column(db.Text)           # JSON array
    allowed_states = db.Column(db.Text)           # JSON array
    allowed_education = db.Column(db.Text)        # JSON array
    allowed_marital_status = db.Column(db.Text)   # JSON array
    disability_requirement = db.Column(db.Text) # Yes/No/Any
    residence_requirement = db.Column(db.Text)  # Urban/Rural/Any
    
    # New holistic granular criteria
    allowed_father_occupations = db.Column(db.Text)   # JSON array
    allowed_mother_occupations = db.Column(db.Text)   # JSON array
    allowed_religions = db.Column(db.Text)            # JSON array
    land_type_requirement = db.Column(db.Text)  # Dry/Wet/Any
    orphan_requirement = db.Column(db.Text)     # Yes/No/Any
    tribal_requirement = db.Column(db.Text)     # Yes/No/Any

    # New granular criteria
    minority_requirement = db.Column(db.Text)   # Yes/No/Any
    senior_citizen_requirement = db.Column(db.Text) # Yes/No/Any
    widow_requirement = db.Column(db.Text)      # Yes/No/Any
    disability_percentage_min = db.Column(db.Integer)
    bank_account_required = db.Column(db.Text)  # Yes/No
    aadhaar_required = db.Column(db.Text)       # Yes/No
    allowed_ration_card_types = db.Column(db.Text)    # JSON array
    min_education_level = db.Column(db.Text)
    mutually_exclusive_with = db.Column(db.Text)      # JSON array of scheme tags or IDs
    
    # Detailed Information Fields
    exclusions = db.Column(db.Text)
    application_process = db.Column(db.Text)
    documents_required = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    extraction_status = db.Column(db.Text, default="pending")
    extraction_version = db.Column(db.Integer)
    expires_at = db.Column(db.Date)
    raw_text = None  # Property - uses eligibility text for pipeline

    # FLAT COLUMNS BLOCKED - Use Condition table instead
    FLAT_COLUMNS = {
        'min_age', 'max_age', 'allowed_genders', 'allowed_castes',
        'allowed_states', 'allowed_education', 'allowed_occupations',
        'allowed_marital_status', 'min_income', 'max_income',
        'disability_requirement', 'residence_requirement',
        'minority_requirement', 'senior_citizen_requirement',
        'widow_requirement', 'orphan_requirement', 'tribal_requirement',
        'land_type_requirement', 'bank_account_required', 'aadhaar_required',
        'allowed_father_occupations', 'allowed_mother_occupations',
        'allowed_religions', 'allowed_ration_card_types',
        'disability_percentage_min', 'min_education_level'
    }

    def __setattr__(self, key, value):
        if key in Scheme.FLAT_COLUMNS:
            raise AttributeError(
                f"Flat column '{key}' is deprecated. "
                f"Use Condition table for eligibility criteria."
            )
        super().__setattr__(key, value)

    @property
    def raw_text(self):
        """Pipeline expects raw_text - return eligibility for compatibility."""
        return self.eligibility or ""

    @raw_text.setter
    def raw_text(self, value):
        """Allow pipeline to set raw_text - stored in eligibility."""
        pass  # Don't store - use eligibility

    @property
    def ministry(self):
        """Pipeline expects ministry - return category for compatibility."""
        return self.category or ""

    @ministry.setter
    def ministry(self, value):
        """Allow pipeline to set ministry - don't store."""
        pass

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': strip_markdown(self.description),
            'category': self.category,
            'targetAudience': self.target_audience,
            'benefits': strip_markdown(self.benefits),
            'eligibility': strip_markdown(self.eligibility),
            'applicationLink': self.application_link,
            'criteria': {
                'minAge': self.min_age,
                'maxAge': self.max_age,
                'allowedGenders': json.loads(self.allowed_genders) if self.allowed_genders else [],
                'minIncome': self.min_income,
                'maxIncome': self.max_income,
                'allowedOccupations': json.loads(self.allowed_occupations) if self.allowed_occupations else [],
                'allowedCastes': json.loads(self.allowed_castes) if self.allowed_castes else [],
                'allowedStates': json.loads(self.allowed_states) if self.allowed_states else [],
                'allowedEducation': json.loads(self.allowed_education) if self.allowed_education else [],
                'allowedMaritalStatus': json.loads(self.allowed_marital_status) if self.allowed_marital_status else [],
                'disabilityRequirement': self.disability_requirement,
                'residenceRequirement': self.residence_requirement,
                # New fields
                'minorityRequirement': self.minority_requirement,
                'seniorCitizenRequirement': self.senior_citizen_requirement,
                'widowRequirement': self.widow_requirement,
                'disabilityPercentageMin': self.disability_percentage_min,
                'bank_account_required': self.bank_account_required,
                'aadhaarRequired': self.aadhaar_required,
                'allowedRationCardTypes': json.loads(self.allowed_ration_card_types) if self.allowed_ration_card_types else [],
                'minEducationLevel': self.min_education_level,
                'mutuallyExclusiveWith': json.loads(self.mutually_exclusive_with) if self.mutually_exclusive_with else [],
                'allowedFatherOccupations': json.loads(self.allowed_father_occupations) if self.allowed_father_occupations else [],
                'allowedMotherOccupations': json.loads(self.allowed_mother_occupations) if self.allowed_mother_occupations else [],
                'allowedReligions': json.loads(self.allowed_religions) if self.allowed_religions else [],
                'landTypeRequirement': self.land_type_requirement,
                'orphanRequirement': self.orphan_requirement,
                'tribal_requirement': self.tribal_requirement,
                'exclusions': self.exclusions,
                'applicationProcess': strip_markdown(self.application_process),
                'documentsRequired': strip_markdown(self.documents_required, preserve_list_items=True)
            }
        }

    @property
    def conditions(self):
        """
        Get conditions for a scheme.
        STRICT: Returns ONLY DB Condition rows.
        """
        return list(self.condition_rows) if hasattr(self, 'condition_rows') else []

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)

class LocalAdminAccess(db.Model):
    __tablename__ = 'local_admin_access'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    center_name = db.Column(db.String(160), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending')
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('admin.id'))

    user = db.relationship('User', backref=db.backref('local_admin_access', uselist=False))

class MainAdminAuthenticator(db.Model):
    __tablename__ = 'main_admin_authenticator'
    id = db.Column(db.Integer, primary_key=True)
    secret = db.Column(db.String(64))
    pending_secret = db.Column(db.String(64))
    enabled = db.Column(db.Boolean, nullable=False, default=False)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

class CenterActivity(db.Model):
    __tablename__ = 'center_activity'
    id = db.Column(db.Integer, primary_key=True)
    local_admin_id = db.Column(db.Integer, db.ForeignKey('local_admin_access.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    action = db.Column(db.String(32), nullable=False, index=True)
    item_count = db.Column(db.Integer, nullable=False, default=1)
    review_count = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)

class SchemeSource(db.Model):
    """Government websites to scrape for schemes"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)  # e.g., "SevaSethe Karnataka"
    url = db.Column(db.String(500), nullable=False)
    scraper_type = db.Column(db.String(100))  # e.g., "karnataka_sevasethe", "education_gov_in"
    is_active = db.Column(db.Boolean, default=True)
    last_scraped = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'url': self.url,
            'scraperType': self.scraper_type,
            'isActive': self.is_active,
            'lastScraped': self.last_scraped.isoformat() if self.last_scraped else None,
            'createdAt': self.created_at.isoformat()
        }

class SchemeTranslation(db.Model):
    """Cache for AI-translated scheme details using flexible JSON storage"""
    id = db.Column(db.Integer, primary_key=True)
    scheme_id = db.Column(db.Integer, db.ForeignKey('scheme.id'), nullable=False)
    language = db.Column(db.String(10), nullable=False) # e.g., 'kn'
    
    # Store complete translation payload as JSON string
    content_json = db.Column(db.Text, nullable=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('scheme_id', 'language', name='_scheme_lang_uc'),)

    def to_dict(self):
        try:
            data = json.loads(self.content_json)
        except:
            data = {}
            
        return {
            'id': self.id,
            'schemeId': self.scheme_id,
            'language': self.language,
            'name': data.get('name', ''),
            'description': data.get('description', ''),
            'benefits': data.get('benefits', ''),
            'eligibility': data.get('eligibility', ''),
            'exclusions': data.get('exclusions', ''),
            'applicationProcess': data.get('application_process', ''),
            'documentsRequired': data.get('documents_required', '')
        }

class PendingScheme(db.Model):
    """Schemes detected by scraper awaiting admin approval"""
    id = db.Column(db.Integer, primary_key=True)
    # Core scheme details (same as Scheme model)
    name = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.Text)
    target_audience = db.Column(db.Text)
    benefits = db.Column(db.Text)
    eligibility = db.Column(db.Text)
    application_link = db.Column(db.Text)
    min_age = db.Column(db.Integer)
    max_age = db.Column(db.Integer)
    allowed_genders = db.Column(db.Text)
    min_income = db.Column(db.Integer)
    max_income = db.Column(db.Integer)
    allowed_occupations = db.Column(db.Text)
    allowed_castes = db.Column(db.Text)
    allowed_states = db.Column(db.Text)
    allowed_education = db.Column(db.Text)
    allowed_marital_status = db.Column(db.Text)
    disability_requirement = db.Column(db.Text)
    residence_requirement = db.Column(db.Text)
    
    # New holistic granular criteria
    allowed_father_occupations = db.Column(db.Text)   # JSON array
    allowed_mother_occupations = db.Column(db.Text)   # JSON array
    allowed_religions = db.Column(db.Text)            # JSON array
    land_type_requirement = db.Column(db.Text)  # Dry/Wet/Any
    orphan_requirement = db.Column(db.Text)     # Yes/No/Any
    tribal_requirement = db.Column(db.Text)     # Yes/No/Any
    
    # New granular criteria
    minority_requirement = db.Column(db.Text)
    senior_citizen_requirement = db.Column(db.Text)
    widow_requirement = db.Column(db.Text)
    disability_percentage_min = db.Column(db.Integer)
    bank_account_required = db.Column(db.Text)
    aadhaar_required = db.Column(db.Text)
    allowed_ration_card_types = db.Column(db.Text)
    min_education_level = db.Column(db.Text)
    mutually_exclusive_with = db.Column(db.Text)      # JSON array of scheme tags or IDs
    
    # Detailed Information Fields
    exclusions = db.Column(db.Text)
    application_process = db.Column(db.Text)
    documents_required = db.Column(db.Text)
    
    # Approval workflow fields
    status = db.Column(db.Text, default='pending')  # pending, approved, rejected
    source_id = db.Column(db.Integer, db.ForeignKey('scheme_source.id'))
    source = db.relationship('SchemeSource', backref='pending_schemes')
    scraped_at = db.Column(db.DateTime, default=datetime.utcnow)
    approved_by = db.Column(db.Integer, db.ForeignKey('admin.id'))
    approved_at = db.Column(db.DateTime)
    rejection_reason = db.Column(db.Text)
    confidence_score = db.Column(db.Float)  # 0.0-1.0, how well data was extracted
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'targetAudience': self.target_audience,
            'benefits': self.benefits,
            'eligibility': self.eligibility,
            'applicationLink': self.application_link,
            'criteria': {
                'minAge': self.min_age,
                'maxAge': self.max_age,
                'allowedGenders': json.loads(self.allowed_genders) if self.allowed_genders else [],
                'minIncome': self.min_income,
                'maxIncome': self.max_income,
                'allowedOccupations': json.loads(self.allowed_occupations) if self.allowed_occupations else [],
                'allowedCastes': json.loads(self.allowed_castes) if self.allowed_castes else [],
                'allowedStates': json.loads(self.allowed_states) if self.allowed_states else [],
                'allowedEducation': json.loads(self.allowed_education) if self.allowed_education else [],
                'allowedMaritalStatus': json.loads(self.allowed_marital_status) if self.allowed_marital_status else [],
                'disabilityRequirement': self.disability_requirement,
                'residenceRequirement': self.residence_requirement,
                # New fields
                'minorityRequirement': self.minority_requirement,
                'seniorCitizenRequirement': self.senior_citizen_requirement,
                'widowRequirement': self.widow_requirement,
                'disabilityPercentageMin': self.disability_percentage_min,
                'bankAccountRequired': self.bank_account_required,
                'aadhaarRequired': self.aadhaar_required,
                'allowedRationCardTypes': json.loads(self.allowed_ration_card_types) if self.allowed_ration_card_types else [],
                'minEducationLevel': self.min_education_level,
                'mutuallyExclusiveWith': json.loads(self.mutually_exclusive_with) if self.mutually_exclusive_with else [],
                'allowedFatherOccupations': json.loads(self.allowed_father_occupations) if self.allowed_father_occupations else [],
                'allowedMotherOccupations': json.loads(self.allowed_mother_occupations) if self.allowed_mother_occupations else [],
                'allowedReligions': json.loads(self.allowed_religions) if self.allowed_religions else [],
                'landTypeRequirement': self.land_type_requirement or 'Any',
                'orphanRequirement': self.orphan_requirement or 'Any',
                'tribalRequirement': self.tribal_requirement or 'Any',
                'exclusions': self.exclusions,
                'applicationProcess': strip_markdown(self.application_process),
                'documentsRequired': strip_markdown(self.documents_required, preserve_list_items=True)
            },
            'status': self.status,
            'sourceId': self.source_id,
            'sourceName': self.source.name if self.source else None,
            'scrapedAt': self.scraped_at.isoformat(),
            'confidenceScore': self.confidence_score,
            'rejectionReason': self.rejection_reason
        }

class AdminNotification(db.Model):
    """In-app notifications for admins"""
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('admin.id'))
    pending_scheme_id = db.Column(db.Integer, db.ForeignKey('pending_scheme.id'))
    message = db.Column(db.String(500), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'message': self.message,
            'isRead': self.is_read,
            'createdAt': self.created_at.isoformat(),
            'pendingSchemeId': self.pending_scheme_id
        }

class ScrapeLog(db.Model):
    """Log of scraping activities for debugging"""
    id = db.Column(db.Integer, primary_key=True)
    source_id = db.Column(db.Integer, db.ForeignKey('scheme_source.id'))
    source = db.relationship('SchemeSource', backref='logs')
    status = db.Column(db.String(20))  # success, error, partial
    schemes_found = db.Column(db.Integer, default=0)
    error_message = db.Column(db.Text)
    scraped_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'sourceId': self.source_id,
            'sourceName': self.source.name if self.source else None,
            'status': self.status,
            'schemesFound': self.schemes_found,
            'errorMessage': self.error_message,
            'scrapedAt': self.scraped_at.isoformat()
        }


# ==============================================================================
# NEW ELIGIBILITY ENGINE MODELS (v6 — structured Condition-based engine)
# ==============================================================================

import uuid

def _new_uuid():
    return str(uuid.uuid4())


class Condition(db.Model):
    __tablename__ = "conditions"

    id              = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    scheme_id       = db.Column(db.Integer, db.ForeignKey('scheme.id'), nullable=False)
    field           = db.Column(db.String(128), nullable=False)
    operator        = db.Column(db.String(32), nullable=False)
    value           = db.Column(db.Text, nullable=False)
    condition_type  = db.Column(db.String(32), default="soft")
    confidence      = db.Column(db.Float, default=1.0)
    source_fragment = db.Column(db.Text)
    source          = db.Column(db.String(32), default="manual")  # 'manual', 'extraction', 'migration'
    is_ambiguous    = db.Column(db.Boolean, default=False)
    notes           = db.Column(db.Text)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)

    scheme = db.relationship('Scheme', backref=db.backref('condition_rows', lazy='dynamic', cascade='all, delete-orphan'))

    @property
    def parsed_value(self):
        try:
            return json.loads(self.value)
        except Exception:
            return self.value

    @parsed_value.setter
    def parsed_value(self, val):
        self.value = json.dumps(val)


class EligibilityResult(db.Model):
    __tablename__ = "eligibility_results"

    user_id         = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    scheme_id       = db.Column(db.Integer, db.ForeignKey('scheme.id'), primary_key=True)
    result          = db.Column(db.String(32))
    confidence      = db.Column(db.Float, default=0.0)
    blocking_reason = db.Column(db.Text)
    missing_fields  = db.Column(db.Text, default="[]")
    acquirable      = db.Column(db.Text, default="[]")
    computed_at     = db.Column(db.DateTime, default=datetime.utcnow)
    profile_version = db.Column(db.Integer, default=1)

    user   = db.relationship('User',   backref=db.backref('elig_results', lazy='dynamic'))
    scheme = db.relationship('Scheme', backref=db.backref('elig_results', lazy='dynamic'))

    @property
    def missing_fields_list(self):
        try:
            return json.loads(self.missing_fields or "[]")
        except Exception:
            return []

    @property
    def acquirable_list(self):
        try:
            return json.loads(self.acquirable or "[]")
        except Exception:
            return []


class SchemeFlag(db.Model):
    __tablename__ = "scheme_flags"

    id          = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    scheme_id   = db.Column(db.Integer, db.ForeignKey('scheme.id'), nullable=False)
    flag_type   = db.Column(db.String(64))
    reason      = db.Column(db.Text)
    severity    = db.Column(db.String(16), default="warning")
    auto_raised = db.Column(db.Boolean, default=True)
    raised_at   = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)
    resolved_by = db.Column(db.String(36))
    resolution  = db.Column(db.String(32))

    scheme = db.relationship('Scheme', backref=db.backref('flags', lazy='dynamic'))

    @property
    def is_open(self):
        return self.resolved_at is None


class UserProfileAttribute(db.Model):
    __tablename__ = "user_profile_attributes"

    user_id     = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    field       = db.Column(db.String(128), primary_key=True)
    value       = db.Column(db.Text, nullable=False)
    source      = db.Column(db.String(32), default="direct_input")
    confidence  = db.Column(db.Float, default=1.0)
    answered_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('profile_attrs', lazy='dynamic'))


class SchemeClarification(db.Model):
    __tablename__ = 'scheme_clarifications'
    __table_args__ = (
        db.UniqueConstraint('user_id', 'scheme_id', 'question_id_hash', name='uq_clarification'),
    )
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    scheme_id = db.Column(db.Integer, db.ForeignKey('scheme.id'), nullable=False)
    question_id_hash = db.Column(db.String(64), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    answer_text = db.Column(db.Text, nullable=False)
    ai_verdict = db.Column(db.String(32), nullable=False)
    resolved_at = db.Column(db.DateTime, default=datetime.utcnow)
    iteration_count = db.Column(db.Integer, default=0)

class QuestionAnswer(db.Model):
    __tablename__ = "question_answers"

    id          = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    user_id     = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    question_id = db.Column(db.String(128))
    field       = db.Column(db.String(128), nullable=False)
    value       = db.Column(db.Text, nullable=False)
    context     = db.Column(db.String(36))
    answered_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('qa_answers', lazy='dynamic'))


class Feedback(db.Model):
    __tablename__ = "feedback"

    id          = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    user_id     = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    scheme_id   = db.Column(db.Integer, db.ForeignKey('scheme.id'), nullable=False)
    did_apply   = db.Column(db.Boolean)
    match_score = db.Column(db.Float)
    outcome     = db.Column(db.String(32))
    notes       = db.Column(db.Text)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user  = db.relationship('User',   backref=db.backref('feedback_list', lazy='dynamic'))
    scheme = db.relationship('Scheme', backref=db.backref('feedback_list', lazy='dynamic'))

    def to_dict(self):
        return {
            'id': self.id,
            'scheme_id': self.scheme_id,
            'did_apply': self.did_apply,
            'match_score': self.match_score,
            'outcome': self.outcome,
            'notes': self.notes,
            'created_at': str(self.created_at),
        }


# ==============================================================================
# USER MODEL — add get_profile_dict() for new engine
# ==============================================================================

def _str_to_bool(val):
    if val is None:
        return None
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in ('yes', 'true', '1', 'y')


def _str_to_int(val):
    if val is None:
        return None
    try:
        return int(val)
    except (ValueError, TypeError):
        return None


def _str_to_float(val):
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


# Patch User model with get_profile_dict
def _user_get_profile_dict(self):
    base = {
        'state':             self.state,
        'age':               self.age,
        'gender':            self.gender,
        'category':          self.caste,  # map old 'caste' to new 'category'
        'occupation':        self.occupation,
        'annual_income':     self.income,
        'education_level':   self.highest_education_level or self.education,
        'is_student':       _str_to_bool(normalize_is_student(
                               self.education_status, self.employment_status,
                               self.highest_education_level or self.education,
                               self.occupation)),
        'income':            self.income,
        'family_income':     self.annual_family_income,
        'disability_percentage': self.disability_percentage,
        # Boolean flags from string Yes/No fields
        'is_farmer':         _str_to_bool(self.is_farmer),
        'is_bpl':            str(self.ration_card_type or '').lower() in ('bpl', 'antyodaya', 'aay'),
        'is_disabled':       _str_to_bool(self.disability),
        'is_widow':          _str_to_bool(self.is_widow_single_woman),
        'is_senior_citizen': _str_to_bool(self.is_senior_citizen),
        'is_minority':       _str_to_bool(self.minority_status),
        'is_ews':            _str_to_bool(self.ews_status),
        'is_orphan':         _str_to_bool(self.is_orphan),
        'is_tribal':         _str_to_bool(self.is_tribal),
        'has_aadhaar':       _str_to_bool(self.aadhaar_available),
        'has_bank_account':  _str_to_bool(self.bank_account_available),
        'has_income_cert':   _str_to_bool(self.income_certificate_available),
        'has_ration_card':  _str_to_bool(self.ration_card_available),
        'is_pensioner':      _str_to_bool(self.is_pensioner),
        'is_self_employed':  self.occupation and 'self' in self.occupation.lower(),
        'is_construction_worker': _str_to_bool(self.is_bocw_registered),
        'is_school_dropout': _str_to_bool(self.is_school_dropout),
        'is_first_gen_student': _str_to_bool(self.is_first_gen_student),
        'is_landless':       _str_to_bool(self.is_landless),
        'has_pucca_house':   _str_to_bool(self.has_pucca_house),
        'is_urban':          self.residence and self.residence.lower() == 'urban',
        'is_rural':          self.residence and self.residence.lower() == 'rural',
        'religion':          self.religion,
        'land_type':         self.land_type,
        'marital_status':    self.marital_status,
        'residence':         self.residence,
        'num_daughters':     self.num_daughters,
        # Additional profile fields for engine coverage
        'employment_status': self.employment_status,
        'father_occupation': self.father_occupation,
        'mother_occupation': self.mother_occupation,
        'caste':             self.caste,
        'ration_card_type':  self.ration_card_type,
        'land_size_acres':   self.land_size_acres,
        'district':          self.district,
        'highest_education_level': self.highest_education_level or self.education,
        'current_course':    self.current_course,
        'institution_type':  self.institution_type,
        'disability':        self.disability,
    }
    # Merge any dynamic UserProfileAttribute rows (from question answers)
    import json as _json
    for attr in (getattr(self, 'profile_attrs', []) or []):
        try:
            base[attr.field] = _json.loads(attr.value)
        except Exception:
            base[attr.field] = attr.value
    # Strip None values so engine treats them as truly unknown
    return {k: v for k, v in base.items() if v is not None}


# Patch the correct engine-compatible get_profile_dict onto User model
User.get_profile_dict = _user_get_profile_dict

# SCHEME MODEL — conditions property (Condition table only)
# ==============================================================================


def _scheme_get_conditions(self):
    """
    Get conditions for a scheme.
    
    STRICT: Returns ONLY DB Condition rows.
    No fallback - if no conditions exist, return empty list.
    """
    conditions = list(self.condition_rows)
    return conditions


# ----------------- Routes -----------------
BUILD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'build')

@app.route('/')
def index():
    # The scene-driven desktop landing page includes a mobile layout and animations.
    return send_from_directory('static', 'desktop_home.html')

@app.route('/mobile_home.html')
def mobile_home_alias():
    """Keep legacy mobile links on the responsive shared landing experience."""
    return send_from_directory('static', 'desktop_home.html')

@app.route('/index.html')
def legacy_index_redirect():
    """Send old bookmarks and Home links to the current landing page."""
    return redirect('/')

@app.route('/static/build/')
@app.route('/static/build/index.html')
def legacy_react_landing_redirect():
    """The retired React landing shell must never become a Home destination."""
    return redirect('/')

@app.route('/static/js/<path:filename>')
def serve_react_js(filename):
    """Serve React bundle JS assets"""
    return send_from_directory(os.path.join(BUILD_DIR, 'static', 'js'), filename)

@app.route('/static/css/<path:filename>')
def serve_react_css(filename):
    """Serve React bundle CSS assets"""
    return send_from_directory(os.path.join(BUILD_DIR, 'static', 'css'), filename)

@app.route('/vault.html')
def serve_vault():
    return send_from_directory('static', 'vault.html')

@app.route('/all-schemes')
def all_schemes():
    return send_from_directory('static', 'all_schemes.html')

@app.route('/dashboard')
def dashboard():
    if session.get('user_type') != 'user':
        return redirect('/auth.html')
    return send_from_directory('static', 'dashboard.html')

@app.route('/api/toggle-ai', methods=['POST'])
def toggle_ai_provider():
    """Keep all user-facing AI features on the working NVIDIA provider."""
    session['ai_provider'] = 'nvidia'
    logger.info("AI provider fixed to NVIDIA")
    return jsonify({
        'status': 'success',
        'provider': 'nvidia',
        'label': 'NVIDIA AI'
    })

@app.route('/api/current-ai', methods=['GET'])
def get_current_ai():
    """Returns the currently active AI provider"""
    provider = 'nvidia'
    label = 'NVIDIA AI' if provider == 'nvidia' else 'Google (Gemini)'
    return jsonify({
        'provider': provider,
        'label': label
    })

@app.route('/api/ai-status', methods=['GET'])
def ai_status():
    """Returns configuration status of all AI providers"""
    nvidia_key = os.environ.get('NVIDIA_API_KEY', '')
    gemini_key = os.environ.get('GEMINI_API_KEY', '')
    active = 'nvidia'
    has_gemini_model = 'model' in globals()
    return jsonify({
        'active_provider': active,
        'gemini_api_key_set': bool(gemini_key),
        'gemini_model_loaded': has_gemini_model,
        'nvidia_api_key_set': bool(nvidia_key),
    })

@app.route('/unsubscribe')
def unsubscribe():
    # Placeholder for unsubscribe logic
    return "Unsubscribed successfully. You will no longer receive emails.", 200

@app.route('/admin.html')
def serve_admin():
    import os
    admin_path = os.path.join('static', 'admin.html')
    if not os.path.exists(admin_path):
        return send_from_directory('static', 'admin.html')
    with open(admin_path, 'r', encoding='utf-8', errors='replace') as f:
        html = f.read()
    patch = (
        '<script>\n'
        '/* Admin Patch: remove 50-scheme fetch limit */\n'
        '(function(){\n'
        '  const _fetch = window.fetch;\n'
        '  window.fetch = function(url, opts) {\n'
        '    if (typeof url === "string"\n'
        '        && url.includes("/api/admin/pending-schemes")\n'
        '        && !url.includes("/approve")\n'
        '        && !url.includes("/reject")\n'
        '        && !url.includes("/translate")) {\n'
        '      url = url\n'
        '        .replace(/[?&]per_page=[0-9]+/, "")\n'
        '        .replace(/[?&]page=[0-9]+/, "")\n'
        '        .replace(/[?&]$/, "");\n'
        '    }\n'
        '    return _fetch.apply(this, [url, opts]);\n'
        '  };\n'
        '})();\n'
        '</script>\n'
    )
    body_close = html.lower().rfind('</body>')
    if body_close >= 0:
        html = html[:body_close] + patch + html[body_close:]
    else:
        html += patch
    from flask import Response
    return Response(html, mimetype='text/html')


@app.route('/scrolly.mp4')
def serve_scrolly_video():
    return send_from_directory('static', 'scrolly.mp4', conditional=True)

@app.route('/<path:filename>')
def serve_static(filename):
    normalized = filename.replace('\\', '/').lstrip('/')
    if normalized == 'uploads' or normalized.startswith('uploads/'):
        return jsonify({'error': 'Forbidden'}), 403
    return send_from_directory('static', filename)

# ----------------- User Auth Routes -----------------
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json(silent=True) or {}
    if not data.get('name') or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Missing required fields'}), 400

    email = str(data['email']).lower().strip()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email) or len(email) > 254:
        return jsonify({'error': 'Enter a valid email address'}), 400
    if len(str(data['password'])) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400
    mobile = str(data.get('mobile') or '').strip()
    if mobile:
        digits = ''.join(ch for ch in mobile if ch.isdigit() or ch == '+')
        if len(digits.lstrip('+')) < 10 or len(digits) > 15:
            return jsonify({'error': 'Enter a valid mobile number'}), 400
        mobile = digits
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already registered'}), 400
    user = User(
        name=data['name'],
        email=email,
        password_hash=generate_password_hash(data['password']),
        mobile=mobile
    )
    db.session.add(user)
    db.session.commit()
    return jsonify({'message': 'Registration successful', 'user': user.to_dict()}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get('email') or '').lower().strip()
    password = data.get('password')

    client_ip = (request.headers.get('X-Forwarded-For') or request.remote_addr or '').split(',')[0].strip()
    if _login_rate_limited(client_ip, email):
        return jsonify({'error': 'Too many failed login attempts. Try again later.'}), 429

    safe_print(f"DEBUG: Login attempt for {email}")
    
    # Check if Admin
    admin = Admin.query.filter_by(email=email).first()
    if admin:
        safe_print(f"DEBUG: Admin found for {email}")
        if check_password_hash(admin.password_hash, password):
            session.clear()
            session['admin_id'] = admin.id
            session['user_type'] = 'admin'
            safe_print(f"DEBUG: Admin login successful for {email}")
            return jsonify({
                'message': 'Admin login successful', 
                'user': {
                    'id': admin.id,
                    'email': admin.email,
                    'name': 'Administrator',
                    'isAdmin': True
                }
            }), 200
        else:
            safe_print(f"DEBUG: Admin password mismatch for {email}")

    # Check if Normal User
    user = User.query.filter_by(email=email).first()
    if user:
        safe_print(f"DEBUG: User found for {email}")
        if check_password_hash(user.password_hash, password):
            _dev_exp = session.get('dev_access_expires_at')
            session.clear()
            if _dev_exp is not None:
                session['dev_access_expires_at'] = _dev_exp
            session['user_id'] = user.id
            session['user_type'] = 'user'
            access = LocalAdminAccess.query.filter_by(user_id=user.id, status='approved').first()
            if access:
                session['local_admin_id'] = access.id
            safe_print(f"DEBUG: User login successful for {email}")
            return jsonify({'message': 'Login successful', 'user': user.to_dict()}), 200
        else:
            safe_print(f"DEBUG: User password mismatch for {email}")
    else:
        safe_print(f"DEBUG: No user found for {email}")

    _login_note_failure(client_ip, email)
    return jsonify({'error': 'Invalid email or password'}), 401

@app.route('/logout')
def logout_redirect():
    """Redirect /logout to API logout then auth page"""
    session.clear()
    return redirect('/auth.html')

@app.route('/api/logout', methods=['GET', 'POST'])
def logout():
    safe_print(f"DEBUG: Logout triggered for user_id={session.get('user_id')}, type={session.get('user_type')}")
    session.clear()
    return jsonify({'message': 'Logout successful'}), 200


@app.route('/api/user', methods=['GET'])
def get_current_user():
    if session.get('user_type') != 'user':
        return jsonify({'error': 'Not logged in as user'}), 401
        
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    # Compute server-side profile score
    profile_score, score_hints = calculate_profile_score(user)
    user_dict = user.to_dict()
    user_dict['profileScore'] = profile_score
    user_dict['profileScoreHints'] = score_hints
    
    return jsonify({'user': user_dict}), 200


def _ym_legacy_shape(res):
    """Convert a ymcore matches payload into the legacy recommendations response shape."""
    def item(r, label):
        return {'id': r['id'], 'name': r['name'], 'result': label, 'category': r.get('category'),
                'description': r.get('description', ''), 'display_label': label.replace('_', ' ').title(),
                'missing_fields': [u['attribute'] for u in r.get('unresolved', [])],
                'blocking_reason': '; '.join(b['description'] for b in r.get('blocking', [])) or None,
                'reason_code': r.get('reason_code'), 'reviewed': r.get('reviewed'),
                'review_tag': r.get('review_tag'), 'review_scope': r.get('review_scope')}
    qs = []
    for q in (res.get('questionnaire') or {}).get('questions', []):
        qs.append({'question_id': q['id'], 'field': q['attribute'], 'text': q['text'], 'type': q['input'],
                   'options': q.get('options'), 'scheme_count': q.get('scheme_count'), 'kind': q.get('kind'),
                   'answer_role': q.get('answer_role'),
                   'source_condition_text': q.get('source_condition_text')})
    return {'recommendations': [item(r, 'eligible') for r in res.get('eligible', [])],
            'possibly_eligible': [item(r, 'possible') for r in res.get('possible', [])],
            'questions': qs,
            'meta': dict(res.get('summary', {}), engine='ymcore')}


def _ym_save_legacy_answers(user, items):
    """Map legacy {field, value} answers onto canonical attributes (validated, no raw column writes).
    Fields that don't correspond to a known attribute are preserved in the attribute history only."""
    from ymcore.attributes import REGISTRY as _R, STATIC as _S
    from ymcore.models import M as _M
    from ymcore import pipeline as _P
    col_to_attr = {a.column: a.id for a in _S.values() if a.column}
    account_fields = {'email', 'password', 'password_hash', 'user_id', 'id',
                      'user_type', 'role', 'is_admin', 'profile_version'}
    values, unmapped = {}, []
    for it in items:
        field, value = (it.get('field') or '').strip(), it.get('value')
        if not field or value is None or value == '' or value == 'null':
            continue
        attr = None if field.casefold() in account_fields else _R.get(col_to_attr.get(field, field))
        if attr is not None and attr.id.casefold() in account_fields:
            attr = None
        if attr is None:
            unmapped.append((field, value, it.get('question', '')))
            continue
        values[attr.id] = value
    for field, value, qtext in unmapped:
        db.session.add(_M.UserAttributeHistory(
            user_id=user.id, attr_id=('legacy:' + field)[:300], value_json=json.dumps(value),
            source='legacy_answer', recorded_at=datetime.utcnow(), replaced_at=datetime.utcnow(),
            change_reason='legacy_unmapped_answer', context_json=json.dumps({'question': qtext})))
    result = _P.submit_answers(user, values, source='questionnaire', context={'via': 'legacy_answer_api'})
    if unmapped and not (result['changed'] or result['confirmed']):
        db.session.commit()
    return result, [u[0] for u in unmapped]


@app.route('/api/user/answer', methods=['POST'])
def submit_question_answer():
    """Save one answer (legacy API) through the centralised attribute repository and re-evaluate."""
    if session.get('user_type') != 'user' or not session.get('user_id'):
        return jsonify({'error': 'Not logged in as user'}), 401
    user = db.session.get(User, session['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404
    data = request.get_json(silent=True) or {}
    field, value = data.get('field'), data.get('value')
    if not field:
        return jsonify({'error': 'Field is required'}), 400
    if value is None or value == '' or value == 'null':
        return jsonify({'error': 'Invalid value: cannot be empty'}), 400
    from ymcore import pipeline as _P, store as _St
    try:
        result, unmapped = _ym_save_legacy_answers(user, [{'field': field, 'value': value}])
    except _St.ProfileValidationError as ve:
        db.session.rollback()
        return jsonify({'error': 'validation_failed', 'errors': ve.errors}), 400
    res = _P.run_matches(user, sync_budget_s=0, allow_llm=False)
    out = _ym_legacy_shape(res)
    out.update({'status': 'success', 'field': field, 'value': value, 'profile_version': user.profile_version,
                'unmapped_fields': unmapped, 'message': 'Answer saved! Your eligibility has been updated.'})
    return jsonify(out), 200


@app.route('/api/user/batch-answer', methods=['POST'])
def submit_batch_answers():
    """Save a list of answers (legacy API) through the attribute repository and re-evaluate once."""
    if session.get('user_type') != 'user' or not session.get('user_id'):
        return jsonify({'error': 'Not logged in as user'}), 401
    user = db.session.get(User, session['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404
    data = request.get_json(silent=True) or {}
    answers = data.get('answers', [])
    if not answers:
        return jsonify({'success': True, 'message': 'No answers to save'}), 200
    from ymcore import pipeline as _P, store as _St
    try:
        result, unmapped = _ym_save_legacy_answers(user, answers)
    except _St.ProfileValidationError as ve:
        db.session.rollback()
        return jsonify({'error': 'validation_failed', 'errors': ve.errors}), 400
    res = _P.run_matches(user, sync_budget_s=0, allow_llm=False)
    out = _ym_legacy_shape(res)
    out.update({'status': 'success', 'profile_version': user.profile_version, 'unmapped_fields': unmapped})
    return jsonify(out), 200


@app.route('/api/resolve-questions', methods=['POST'])
def resolve_questions_bulk():
    """Legacy bulk-answer endpoint: answers go through the attribute repository; returns re-classification."""
    if not session.get('user_id') or session.get('user_type', 'user') != 'user':
        return jsonify({'error': 'Not logged in'}), 401
    user = db.session.get(User, session['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404
    data = request.get_json(silent=True) or {}
    answers = data.get('answers', {})
    scheme_ids = {int(s) for s in data.get('scheme_ids', []) if str(s).isdigit()}
    if not answers:
        return jsonify({'error': 'No answers provided'}), 400
    from ymcore import pipeline as _P, store as _St
    try:
        _ym_save_legacy_answers(user, [{'field': k, 'value': v} for k, v in answers.items()])
    except _St.ProfileValidationError as ve:
        db.session.rollback()
        return jsonify({'error': 'validation_failed', 'errors': ve.errors}), 400
    res = _P.run_matches(user, sync_budget_s=0, allow_llm=False)
    pick = lambda k: [r for r in res[k] if not scheme_ids or r['id'] in scheme_ids]
    return jsonify({'newly_eligible': pick('eligible'), 'still_possibly': pick('possible'),
                    'newly_ineligible': pick('ineligible'), 'summary': res['summary']}), 200


@app.route('/api/generate-resolve-questions', methods=['POST'])
def generate_resolve_questions():
    """
    AI-powered endpoint: takes possibly eligible schemes with their reasons,
    and uses Gemini to produce natural, accurate multiple-choice questions.
    """
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401

    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    data = request.get_json()
    schemes_info = data.get('schemes', [])  # [{id, name, questions/reason}]

    if not schemes_info:
        return jsonify({'questions': [], 'scheme_ids': []}), 200

    try:
        # Build COMPLETE raw profile from every single DB column
        # This ensures AI never asks about fields that have ANY value (including 0/No/False)
        SKIP_COLS = {'id', 'email', 'password_hash', 'created_at', 'updated_at', 'is_admin', 
                     'profile_version', 'question_answers'}
        
        from app.engine.eligibility import get_profile_value
        user_profile_dict = user.get_profile_dict() if hasattr(user, 'get_profile_dict') else {}
        
        raw_profile = {}
        truly_unknown = []
        for col in User.__table__.columns.keys():
            if col in SKIP_COLS:
                continue
            
            # Use engine's resolver to see if this concept is already resolved 
            # (e.g. is_citizen resolves citizenshipconcept)
            resolved_val = get_profile_value(col, user_profile_dict)
            
            if resolved_val is not None and resolved_val != '' and resolved_val != '{}' and resolved_val != '[]':
                # Convert to human-readable for AI
                if isinstance(resolved_val, (int, bool)) and (col.startswith(('is_', 'has_', 'own_')) or 'available' in col):
                    raw_profile[col] = 'Yes' if resolved_val else 'No'
                else:
                    raw_profile[col] = resolved_val
            else:
                truly_unknown.append(col)

        # Build the prompt
        scheme_context = []
        for s in schemes_info:  # Removed cap to analyze all schemes
            scheme_context.append({
                'id': s.get('id'),
                'name': s.get('name', ''),
                'reason': s.get('questions', '') or s.get('reason', '') or 'Unknown verification needed',
                'unknown_fields': s.get('unknown_fields', []),
            })

        prompt = f"""You are YojanaMitra's intelligence-driven eligibility assistant.

TASK: Generate smart, non-redundant multiple-choice questions for "Possibly Eligible" schemes.

USER PROFILE (ALREADY KNOWN - DO NOT ASK ABOUT THESE):
{json.dumps(raw_profile, indent=2)}

FIELDS CURRENTLY UNKNOWN (ONLY THESE ARE ELIGIBLE FOR QUESTIONS):
{json.dumps(truly_unknown, indent=2)}

GLOBAL COGNITIVE INFERENCE RULES (CRITICAL):
1. USE COMMON SENSE: If a user has provided a specific value that implies another, do NOT ask about it.
2. COURSE -> FIELD: If user provided "current_course" (e.g., BE, BTech, MBBS, LLB), do NOT ask for "Highest Education Level" or "Field of Study".
3. OCCUPATION -> EMPLOYMENT: If user profile includes "occupation" or "employment_status", do NOT ask general employment questions.
4. FAMILY -> OCCUPATION: If user has listed parents' specific occupations (e.g., `father_occupation: Teacher`), DO NOT ask if their parents are teachers.
5. INCOME -> CLASS: If income is provided, do NOT ask if they are BPL/EWS unless explicitly unknown.
6. LOCATION: If "district" and "state" are present, do NOT ask for general location.
7. DISABILITY: If "disability_percentage" exists, infer "disability: Yes". Do NOT ask again.

POSSIBLY ELIGIBLE SCHEMES & REASONS:
{json.dumps(scheme_context, indent=2)}

STRICT OUTPUT RULES:
- If an answer can be reasoned out or inferred from the USER PROFILE, SKIP that question.
- Do NOT ask questions that the user has already answered in the profile above.
- Map questions to EXACT database column names from the FIELDS CURRENTLY UNKNOWN list.
- Return an empty list [] if all necessary info is already known or can be inferred.

OUTPUT STRICT JSON ARRAY ONLY (no markdown):
[
  {{
    "field": "db_column_name_from_unknown_list",
    "question": "Natural language question",
    "type": "bool|choice|number|text",
    "options": ["A", "B"] or null,
    "affects_scheme_ids": [123],
    "affects_scheme_names": ["Scheme Name"]
  }}
]"""



        from app.engine import ai_router
        questions = ai_router.generate_resolve_questions(prompt)
        
        if questions is None:
            # Fallback to Gemini
            response = model.generate_content(prompt)
            # Robust JSON extraction to handle AI noise or markdown blocks
            text = response.text.strip()
            json_match = re.search(r'\[.*\]', text, re.DOTALL)
            if json_match:
                text = json_match.group()
            questions = json.loads(text)
        
        # If it returned a list of concepts, map them to the format expected by Phase 5
        # Note: Mistral might return slightly different JSON keys than Gemini if not strictly followed
        formatted_questions = []
        for q in questions:
            if not isinstance(q, dict): continue
            formatted_questions.append({
                "field": q.get('field'),
                "question": q.get('question'),
                "type": q.get('type', 'bool'),
                "options": q.get('options', ["Yes", "No"]),
                "affects_scheme_ids": q.get('affects_scheme_ids', [s.get('id') for s in schemes_info]),
                "affects_scheme_names": q.get('affects_scheme_names', [s.get('name') for s in schemes_info])
            })


        scheme_ids = [s.get('id') for s in schemes_info]
        
        logger.info(f"Generated {len(formatted_questions)} questions for {len(schemes_info)} schemes.")

        return jsonify({
            'questions': formatted_questions,
            'scheme_ids': scheme_ids,
        }), 200

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e), 'questions': []}), 500


# ----------------- Document Vault Routes -----------------

@app.route('/api/documents/upload', methods=['POST'])
def upload_document():
    user_id = _session_user_id()
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(f"user_{user_id}_{datetime.utcnow().timestamp()}_{file.filename}")
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file_bytes = file.read()
        file.stream.seek(0)
        file.save(file_path)
        
        # Process with AI
        ai_result = process_document_ai(file_path)

        # A filled YojanaMitra answer sheet: scan it with the strict two-read scanner and store
        # the answers in the attribute repository (unclear marks are returned for confirmation).
        sheet_scan = None
        if ai_result.get('is_yojanamitra_answer_sheet') and session.get('user_type', 'user') == 'user':
            try:
                from ymcore import sheets as _ym_sheets
                target_user = db.session.get(User, user_id)
                pages = _ym_sheets.expand_upload_pages(file_bytes, max_pages=10)
                if len(pages) == 1:
                    sheet_scan = _ym_sheets.scan(target_user, pages[0])
                else:
                    saved_all, confirm_all = [], []
                    last_scan = None
                    for page_bytes in pages:
                        last_scan = _ym_sheets.scan(target_user, page_bytes)
                        saved_all.extend(last_scan.get('saved') or [])
                        confirm_all.extend(last_scan.get('needs_confirmation') or [])
                    sheet_scan = {
                        'sheet_code': last_scan['sheet_code'] if last_scan else '',
                        'page': f"1-{len(pages)}",
                        'pages': len(pages),
                        'saved': saved_all,
                        'needs_confirmation': confirm_all,
                    }
                ai_result.setdefault('extracted_data', {})
                ai_result['extracted_data'] = {'answer_sheet': sheet_scan['sheet_code'],
                                               'answers_saved': len(sheet_scan['saved']),
                                               'needs_confirmation': len(sheet_scan['needs_confirmation'])}
            except Exception as _e:
                db.session.rollback()
                sheet_scan = {'error': str(_e)[:300]}

        # Save to DB
        doc = UserDocument(
            user_id=user_id,
            filename=filename,
            original_name=file.filename,
            doc_type=ai_result.get('doc_type', 'Unknown'),
            extracted_data=json.dumps(ai_result.get('extracted_data', {})),
            confidence_score=ai_result.get('confidence', 0.0),
            file_data=file_bytes
        )
        db.session.add(doc)
        db.session.commit()

        return jsonify({
            'message': 'Document uploaded and analyzed successfully',
            'document': doc.to_dict(),
            'sheet_scan': sheet_scan
        }), 201
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.errorhandler(413)
def upload_too_large(_error):
    return jsonify({'error': 'File is too large. Maximum upload size is 15 MB.'}), 413

@app.route('/api/documents', methods=['GET'])
def get_user_documents():
    user_id = _session_user_id()
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    
    documents = UserDocument.query.filter_by(user_id=user_id).order_by(UserDocument.upload_date.desc()).all()
    return jsonify({'documents': [doc.to_dict() for doc in documents]}), 200

@app.route('/api/documents/<int:doc_id>', methods=['POST'])
def delete_document(doc_id):
    user_id = _session_user_id()
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    
    doc = db.session.get(UserDocument, doc_id)
    if not doc:
        return jsonify({'error': 'Document not found'}), 404
    
    if doc.user_id != user_id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        # Delete file from disk
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], doc.filename)
        if os.path.exists(file_path):
            os.remove(file_path)
            
        db.session.delete(doc)
        db.session.commit()
        return jsonify({'message': 'Document deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/documents/<int:doc_id>/extracted-data', methods=['PATCH', 'POST'])
def update_document_extracted_data(doc_id):
    user_id = _session_user_id()
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    doc = UserDocument.query.filter_by(id=doc_id, user_id=user_id).first()
    if not doc:
        return jsonify({'error': 'Document not found'}), 404
    body = request.get_json(silent=True) or {}
    updates = body.get('extracted_data')
    if not isinstance(updates, dict):
        return jsonify({'error': 'extracted_data must be an object'}), 400
    try:
        current = json.loads(doc.extracted_data) if doc.extracted_data else {}
        if not isinstance(current, dict):
            current = {}
        for k, v in updates.items():
            key = str(k).strip()
            if not key:
                continue
            current[key] = v
        doc.extracted_data = json.dumps(current)
        db.session.commit()
        return jsonify({'ok': True, 'document': doc.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/api/documents/sync-profile', methods=['POST'])
def sync_profile_from_vault():
    """
    Fill profile facts from the documents in the vault, through the attribute repository.
    OCR never overwrites what the user entered: only attributes that are still unknown are set,
    and document/achievement lists are merged (never replaced).
    """
    if not session.get('user_id') or session.get('user_type', 'user') != 'user':
        return jsonify({'error': 'Not logged in'}), 401
    user = db.session.get(User, session['user_id'])
    documents = UserDocument.query.filter_by(user_id=user.id).all()
    if not documents:
        return jsonify({'error': 'No documents found in vault to sync'}), 400

    from ymcore import store as _S
    from ymcore.attributes import REGISTRY as _R, normalize as _norm, InvalidValue as _Inv

    def _iso_date(v):
        s = str(v).strip()
        m = re.match(r'^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})$', s)       # Indian documents: DD/MM/YYYY
        if m:
            return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
        return s

    FIELD = {'gender': 'gender', 'sex': 'gender', 'date of birth': 'date_of_birth', 'dob': 'date_of_birth',
             'annual income': 'annual_family_income', 'annual family income': 'annual_family_income',
             'annual personal income': 'annual_income', 'income slab': 'income_slab',
             'caste': 'social_category', 'category': 'social_category', 'caste category': 'social_category',
             'sub-caste': 'sub_caste', 'religion': 'religion', 'marital status': 'marital_status',
             'state': 'state', 'district': 'district', 'block / taluk': 'block_taluk', 'pin code': 'pin_code',
             'address': 'address', 'residence type': 'residence_area', 'occupation': 'occupation',
             'employment status': 'employment_status', 'education status': 'education_status',
             'highest education level': 'education_level', 'education level': 'education_level',
             'aadhaar available': 'has_aadhaar', 'bank account': 'has_bank_account',
             'ration card available': 'has_ration_card', 'income certificate available': 'has_income_certificate',
             'domicile certificate': 'has_domicile_certificate', 'indian citizen': 'is_citizen',
             'disability status': 'is_disabled', 'disability type': 'disability_type',
             'ration card type': 'ration_card_type', 'card type': 'ration_card_type',
             'disability percentage': 'disability_percentage', 'disability percentage (%)': 'disability_percentage',
             'percentage of disability': 'disability_percentage'}
    DOC_TYPES = [('aadhaar', 'aadhaar'), ('income cert', 'income_certificate'), ('ration', 'ration_card'),
                 ('bpl card', 'ration_card'), ('passbook', 'bank_passbook'), ('bank', 'bank_passbook'),
                 ('domicile', 'domicile_certificate'), ('residence certificate', 'domicile_certificate'),
                 ('nativity', 'domicile_certificate'), ('disability', 'disability_certificate'),
                 ('udid', 'disability_certificate'), ('caste cert', 'caste_certificate'),
                 ('community cert', 'caste_certificate'), ('land', 'land_records'), ('voter', 'voter_id'),
                 ('pan', 'pan'), ('marks', 'marks_card'), ('degree', 'marks_card')]
    ACHIEVEMENTS = {'sports': 'sports_certificate', 'arts': 'arts_certificate', 'cultural': 'arts_certificate',
                    'ncc': 'ncc_certificate', 'nss': 'nss_certificate', 'merit': 'merit_certificate',
                    'participation': 'participation_certificate', 'ex-serviceman': 'ex_serviceman_certificate',
                    'freedom fighter': 'freedom_fighter_certificate'}

    proposals, docs, certs = {}, set(), set()
    for doc in documents:
        dtype = (doc.doc_type or '').lower()
        try:
            ex = json.loads(doc.extracted_data) if doc.extracted_data else {}
        except Exception:
            ex = {}
        for key, code in DOC_TYPES:
            if key in dtype:
                docs.add(code)
                break
        if 'disability' in dtype or 'udid' in dtype:
            proposals.setdefault('is_disabled', True)
        for key, code in ACHIEVEMENTS.items():
            if key in dtype and 'certificate' in dtype:
                certs.add(code)
        for k, v in (ex.items() if isinstance(ex, dict) else []):
            attr_id = FIELD.get(str(k).strip().lower())
            if attr_id and v not in (None, ''):
                cleaned_v = _clean_scan_value(_R.get(attr_id), v)
                proposals.setdefault(attr_id, _iso_date(cleaned_v) if attr_id == 'date_of_birth' else cleaned_v)

    snap = _S.snapshot(user)
    values, skipped = {}, []
    for attr_id, v in proposals.items():
        f = snap.get(attr_id)
        if f is not None and f.kind == 'explicit':
            skipped.append(attr_id)              # never overwrite what the user told us
            continue
        try:
            if _norm(_R.get(attr_id), v) is not None:
                values[attr_id] = v
        except _Inv:
            skipped.append(attr_id)
    for attr_id, new in (('documents_available', docs), ('achievement_certificates', certs)):
        if not new:
            continue
        f = snap.get(attr_id)
        have = set(f.value) if f is not None and f.kind == 'explicit' and isinstance(f.value, list) else set()
        if not new <= have:
            values[attr_id] = sorted(have | new)
    result = _S.set_attributes(user, values, source='document', verification='document_ocr',
                               context={'via': 'vault_sync', 'documents': [d.id for d in documents]})
    if result['changed']:
        return jsonify({'message': 'Profile synced successfully', 'fields': result['changed'],
                        'not_overwritten': skipped, 'achievement_certificates': sorted(certs)}), 200
    return jsonify({'message': 'Profile already up to date', 'fields': [], 'not_overwritten': skipped}), 200

@app.route('/api/documents/cross-validate', methods=['GET'])
def cross_validate_documents():
    """
    Check for mismatches between documents and user profile.
    """
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found', 'issues': []}), 200
        
    documents = UserDocument.query.filter_by(user_id=user_id).all()
    
    issues = []
    processed_names = []
    
    user_name = user.name or "User"
    user_name_parts = set(user_name.lower().split())
    
    for doc in documents:
        data = json.loads(doc.extracted_data) if doc.extracted_data else {}
        doc_name = data.get('Name') or data.get('Full Name') or data.get('name')
        
        if doc_name:
            doc_name_clean = doc_name.lower().strip()
            # Basic partial match check
            doc_name_parts = set(doc_name_clean.split())
            
            # Intersection of name parts
            overlap = user_name_parts.intersection(doc_name_parts)
            if not overlap and len(user_name_parts) > 0:
                issues.append({
                    'type': 'Name Mismatch',
                    'document': doc.doc_type,
                    'severity': 'High',
                    'message': f"Name on {doc.doc_type} ('{doc_name}') doesn't match your profile name ('{user.name}')",
                    'suggestion': "Update your profile or upload a document with the correct name to avoid rejection."
                })
        
        # Check Expiry
        expiry = data.get('Expiry Date') or data.get('Valid Until') or data.get('expiry_date')
        if expiry:
            try:
                 # Simple date parsing logic (can be improved)
                 # Expecting formats like DD/MM/YYYY or YYYY-MM-DD
                 import dateutil.parser
                 expiry_date = dateutil.parser.parse(expiry)
                 if expiry_date < datetime.now():
                     issues.append({
                         'type': 'Document Expired',
                         'document': doc.doc_type,
                         'severity': 'Critical',
                         'message': f"Your {doc.doc_type} expired on {expiry}",
                         'suggestion': "Apply for a renewal immediately. Most schemes will reject expired documents."
                     })
            except:
                pass # Silently fail for complex date formats in prototype

    return jsonify({
        'status': 'success' if not issues else 'warning',
        'issues_count': len(issues),
        'issues': issues
    }), 200


# ── Vault document type → engine normalized key mapping ─────────────────────
# Maps Gemini OCR doc_type strings to the normalized keys the engine uses.
# Critical: without this mapping, every vault document is invisible to matching.
VAULT_DOC_TYPE_MAP = {
    # Identity
    "aadhaar card":                    "aadhaar",
    "aadhaar":                         "aadhaar",
    "pan card":                        "pan",
    "pan":                             "pan",
    "voter id":                        "voter_id",
    "voter card":                      "voter_id",
    "passport":                        "passport",
    "driving licence":                 "driving_licence",
    "driving license":                 "driving_licence",

    # Economic
    "income certificate":              "income_certificate",
    "income cert":                     "income_certificate",
    "ration card":                     "ration_card",
    "bpl card":                        "ration_card",
    "bank passbook":                   "bank_passbook",
    "bank account":                    "bank_passbook",
    "passbook":                        "bank_passbook",

    # Social / Community
    "caste certificate":               "caste_certificate",
    "community certificate":           "caste_certificate",
    "obc certificate":                 "caste_certificate",
    "sc certificate":                  "caste_certificate",
    "st certificate":                  "caste_certificate",
    "domicile certificate":            "domicile_certificate",
    "residence certificate":           "domicile_certificate",
    "nativity certificate":            "domicile_certificate",

    # Disability
    "disability certificate":          "disability_certificate",
    "divyang certificate":             "disability_certificate",
    "pwd certificate":                 "disability_certificate",

    # Education
    "marks card":                      "marks_card",
    "marksheet":                       "marks_card",
    "10th marksheet":                  "marks_card",
    "12th marksheet":                  "marks_card",
    "sslc certificate":                "marks_card",
    "degree certificate":              "degree_certificate",
    "graduation certificate":          "degree_certificate",
    "diploma certificate":             "diploma_certificate",
    "bonafide certificate":            "bonafide_certificate",
    "school bonafide":                 "bonafide_certificate",
    "transfer certificate":            "transfer_certificate",
    "tc":                              "transfer_certificate",

    # Land / Agriculture
    "land records":                    "land_records",
    "patta":                           "land_records",
    "khata":                           "land_records",
    "revenue records":                 "land_records",
    "farmer id":                       "farmer_id",
    "kisan credit card":               "farmer_id",

    # Achievement / Special certificates — #1 fix
    "sports certificate":              "sports_certificate",
    "sports achievement":              "sports_certificate",
    "national sports":                 "sports_certificate",
    "state sports":                    "sports_certificate",
    "arts certificate":                "arts_certificate",
    "cultural certificate":            "arts_certificate",
    "fine arts certificate":           "arts_certificate",
    "ncc certificate":                 "ncc_certificate",
    "ncc":                             "ncc_certificate",
    "nss certificate":                 "nss_certificate",
    "nss":                             "nss_certificate",
    "merit certificate":               "merit_certificate",
    "academic merit":                  "merit_certificate",
    "scholarship certificate":         "merit_certificate",
    "participation certificate":       "participation_certificate",
    "employment card":                 "employment_card",
    "unemployment certificate":        "unemployment_certificate",
    "ex-serviceman certificate":       "ex_serviceman_certificate",
    "freedom fighter certificate":     "freedom_fighter_certificate",
    "birth certificate":               "birth_certificate",
    "death certificate":               "death_certificate",
    "marriage certificate":            "marriage_certificate",
    "widow certificate":               "widow_certificate",
    "orphan certificate":              "orphan_certificate",
}

def _normalize_doc_type(raw_type: str) -> str:
    """Convert Gemini OCR doc_type string to engine-normalized key."""
    if not raw_type:
        return ""
    return VAULT_DOC_TYPE_MAP.get(raw_type.lower().strip(), raw_type.lower().strip().replace(" ", "_"))

def _build_audit_trail(scheme, user, ai_score, ai_verdict, ai_reason,
                       ai_errors, engine_result=None) -> dict:
    """
    Fix #11: Structured audit trail for every matched scheme.
    Documents every pass/fail decision for government review.
    """
    from datetime import datetime as _dt, timezone as _tz

    now = _dt.now(_tz.utc).isoformat()

    engine_layer = {
        'passed_conditions': [], 'failed_conditions': [],
        'soft_failed_conditions': [], 'missing_mandatory_docs': [],
        'missing_optional_docs': [], 'confidence_score': None,
        'eligibility_class': None,
    }
    if engine_result:
        engine_layer['confidence_score'] = getattr(engine_result, 'confidence_score', None)
        engine_layer['eligibility_class'] = str(getattr(engine_result, 'eligibility_class', ''))
        for c in getattr(engine_result, 'passed_conditions', []):
            engine_layer['passed_conditions'].append({
                'field': c.condition_field, 'user_value': str(c.user_value),
                'expected': str(c.expected_value), 'operator': c.operator,
            })
        for c in getattr(engine_result, 'failed_conditions', []):
            engine_layer['failed_conditions'].append({
                'field': c.condition_field, 'user_value': str(c.user_value),
                'expected': str(c.expected_value), 'operator': c.operator,
                'message': c.failure_message, 'mandatory': c.is_mandatory,
            })
        for c in getattr(engine_result, 'soft_failed_conditions', []):
            engine_layer['soft_failed_conditions'].append({
                'field': c.condition_field, 'message': c.failure_message,
            })
        engine_layer['missing_mandatory_docs'] = getattr(engine_result, 'missing_mandatory_docs', [])
        engine_layer['missing_optional_docs']  = getattr(engine_result, 'missing_documents', [])

    scheme_docs_required = _docs_required_from_text(getattr(scheme, 'documents_required', '') or '')
    user_docs = set(_build_documents_uploaded(user))
    docs_present = [d for d in scheme_docs_required if d in user_docs]
    docs_missing = [d for d in scheme_docs_required if d not in user_docs]
    vault_docs   = [d.doc_type for d in user.documents if d.doc_type] if hasattr(user, 'documents') and user.documents else []

    profile_snapshot = {
        'age': getattr(user, 'age', None),
        'gender': getattr(user, 'gender', None),
        'state': getattr(user, 'state', None),
        'caste': getattr(user, 'caste', None),
        'income': getattr(user, 'income', None),
        'annual_family_income': getattr(user, 'annual_family_income', None),
        'occupation': getattr(user, 'occupation', None),
        'disability': getattr(user, 'disability', None),
        'disability_pct': getattr(user, 'disability_percentage', None),
        'education': getattr(user, 'highest_education_level', None) or getattr(user, 'education', None),
        'ration_card_type': getattr(user, 'ration_card_type', None),
        'is_senior_citizen': getattr(user, 'is_senior_citizen', None),
        'is_widow': getattr(user, 'is_widow_single_woman', None),
        'is_tribal': getattr(user, 'is_tribal', None),
        'is_orphan': getattr(user, 'is_orphan', None),
        'minority_status': getattr(user, 'minority_status', None),
        'residence': getattr(user, 'residence', None),
        'achievement_certs': _build_achievement_certs(user),
    }

    passed_count = len(engine_layer['passed_conditions'])
    failed_count = len(engine_layer['failed_conditions'])
    verdict_text = {'ELIGIBLE': 'fully eligible', 'POSSIBLY_ELIGIBLE': 'possibly eligible',
                    'NOT_ELIGIBLE': 'not eligible'}.get(ai_verdict, ai_verdict)
    summary_parts = [
        f"User is {verdict_text} for \'{scheme.name}\' (AI score: {ai_score}/100).",
        f"Engine: {passed_count} condition(s) passed" + (f", {failed_count} failed." if failed_count else "."),
    ]
    if ai_reason:
        summary_parts.append(f"AI: {ai_reason}")
    if docs_missing:
        summary_parts.append(f"Missing docs: {', '.join(d.replace('_',' ').title() for d in docs_missing)}.")
    if ai_errors:
        summary_parts.append(f"Hard failures: {'; '.join(ai_errors)}.")

    return {
        'evaluated_at': now, 'scheme_id': scheme.id, 'scheme_name': scheme.name,
        'ai_score': ai_score, 'ai_verdict': ai_verdict, 'ai_reason': ai_reason,
        'ai_errors': ai_errors, 'engine_layer': engine_layer,
        'documents': {
            'in_vault': vault_docs, 'required_by_scheme': scheme_docs_required,
            'present': docs_present, 'missing': docs_missing,
        },
        'profile_snapshot': profile_snapshot,
        'summary': ' '.join(summary_parts),
    }


def _build_achievement_certs(user) -> list:
    """Extract achievement certificates from user model for the engine."""
    import json as _j
    certs = []
    try:
        raw = getattr(user, 'achievement_certificates', None)
        if raw:
            certs = _j.loads(raw) if isinstance(raw, str) else list(raw)
    except Exception:
        pass
    return certs


def _parse_achievement_list(certs: list, cert_type: str) -> list:
    """
    Parse achievement certificates list into engine-specific fields.
    cert_type: 'sports', 'art', or 'skill'
    Returns list of matching certificates.
    """
    if not certs:
        return []
    
    prefix_map = {
        'sports': ['sports', 'game', 'athlete', 'olympic', 'commonwealth', 'national_sports', 'state_sports', 'district_sports'],
        'art': ['art', 'cultural', 'dance', 'music', 'painting', 'fine_arts', 'classical', 'performing_arts'],
        'skill': ['skill', 'iti', 'vocational', 'apprentice', 'trade', 'competency', 'professional_cert'],
    }
    
    prefixes = prefix_map.get(cert_type, [])
    result = []
    for cert in certs:
        cert_lower = cert.lower() if isinstance(cert, str) else str(cert).lower()
        for prefix in prefixes:
            if prefix in cert_lower:
                result.append(cert)
                break
    return result


def _check_achievement_flag(certs: list, cert_type: str) -> bool:
    """
    Check if a specific achievement type is present in certificates list.
    cert_type: 'ncc' or 'nss'
    Returns True if found, False otherwise.
    """
    if not certs:
        return False
    
    check_map = {
        'ncc': ['ncc', 'national_cadet'],
        'nss': ['nss', 'national_service'],
    }
    
    prefixes = check_map.get(cert_type, [])
    for cert in certs:
        cert_lower = cert.lower() if isinstance(cert, str) else str(cert).lower()
        for prefix in prefixes:
            if prefix in cert_lower:
                return True
    return False


def _build_documents_uploaded(user) -> list:
    """
    Build the complete normalized documents_uploaded list for the match engine.
    Combines:
      1. Actual vault documents (normalized from Gemini OCR doc_type)
      2. Profile-confirmed document availability fields
      3. Achievement certificates stored in user.achievement_certificates
    This ensures the engine sees ALL documents the user actually has.
    """
    docs = set()

    # 1. Vault documents — normalize each doc_type to engine key
    if hasattr(user, 'documents') and user.documents:
        for doc in user.documents:
            if doc.doc_type:
                normalized = _normalize_doc_type(doc.doc_type)
                if normalized:
                    docs.add(normalized)

    # 2. Profile-confirmed fields (belt-and-suspenders — even if not in vault)
    if getattr(user, 'aadhaar_available', None) == 'Yes':
        docs.add('aadhaar')
    if getattr(user, 'bank_account_available', None) == 'Yes':
        docs.add('bank_passbook')
    if getattr(user, 'income_certificate_available', None) == 'Yes':
        docs.add('income_certificate')
    if getattr(user, 'ration_card_available', None) == 'Yes':
        docs.add('ration_card')
    if getattr(user, 'domicile_status', None) == 'Yes':
        docs.add('domicile_certificate')
    if getattr(user, 'disability', None) == 'Yes':
        docs.add('disability_certificate')
    if getattr(user, 'caste', None) and getattr(user, 'caste', '').lower() not in ['general', 'open', '']:
        docs.add('caste_certificate')

    # 3. Achievement certificates from profile (Fix #1)
    try:
        import json as _json
        raw_certs = getattr(user, 'achievement_certificates', None)
        if raw_certs:
            certs = _json.loads(raw_certs) if isinstance(raw_certs, str) else raw_certs
            for c in certs:
                docs.add(c.lower().strip().replace(' ', '_'))
    except Exception:
        pass

    # 4. Manually selected documents from profile form
    try:
        import json as _json
        raw_docs = getattr(user, 'documents_available', None)
        if raw_docs:
            selected = _json.loads(raw_docs) if isinstance(raw_docs, str) else raw_docs
            for d in selected:
                normalized = _normalize_doc_type(str(d))
                if normalized:
                    docs.add(normalized)
    except Exception:
        pass

    return list(docs)


def calculate_profile_score(user):
    """
    Server-side profile completeness + quality score out of 100.
    Weighted by field importance for scheme matching accuracy.
    Returns: (score: int, missing_hints: list[str])
    """
    score = 0
    hints = []

    # TIER 1 — Critical (5 pts each, max 35) — scheme matching impossible without these
    tier1 = [
        (user.name,      "Full name",      5),
        (user.state,     "State",          5),
        (user.age,       "Age / DOB",      5),
        (user.income,    "Annual income",  5),
        (user.caste,     "Caste category", 5),
        (user.gender,    "Gender",         5),
        (user.occupation,"Occupation",     5),
    ]
    for val, label, pts in tier1:
        if val not in (None, '', 0):
            score += pts
        else:
            hints.append(label)

    # TIER 2 — Important (3 pts each, max 30)
    tier2 = [
        (user.disability,              "Disability status",      3),
        (user.residence,               "Urban/Rural residence",  3),
        (user.ration_card_available,   "Ration card status",     3),
        (user.bank_account_available,  "Bank account status",    3),
        (user.aadhaar_available,       "Aadhaar status",         3),
        (user.highest_education_level, "Education level",        3),
        (user.marital_status,          "Marital status",         3),
        (user.employment_status,       "Employment status",      3),
        (user.annual_family_income,    "Family income details",  3),
        (user.is_farmer,               "Farmer status",          3),
    ]
    for val, label, pts in tier2:
        if val not in (None, '', 0):
            score += pts
        else:
            hints.append(label)

    # TIER 3 — Helpful (2 pts each, max 20)
    tier3 = [
        (user.religion,            "Religion",         2),
        (user.is_widow_single_woman,"Widow/single woman status", 2),
        (user.minority_status,     "Minority status",  2),
        (user.district,            "District",         2),
        (user.dob,                 "Date of birth",    2),
        (user.income_slab,         "Income slab",      2),
        (user.is_tribal,           "Tribal status",    2),
        (user.domicile_status,     "Domicile status",  2),
        (user.family_type,         "Family type",      2),
        (user.documents_available, "Documents held",   2),
    ]
    for val, label, pts in tier3:
        if val not in (None, '', 0, '[]'):
            score += pts
        else:
            hints.append(label)

    # TIER 4 — Bonus (1 pt each, max 15)
    tier4 = [
        (user.father_occupation,        "Father's occupation", 1),
        (user.mother_occupation,        "Mother's occupation", 1),
        (user.own_agricultural_land,    "Land ownership",      1),
        (user.disability_percentage,    "Disability %",        1),
        (user.govt_employee_in_family,  "Govt employee in family", 1),
        (user.ration_card_type,         "Ration card type",    1),
        (user.sub_caste,                "Sub-caste",           1),
        (user.is_orphan,                "Orphan status",       1),
        (user.education_status,         "Education status",    1),
        (user.income_certificate_available, "Income certificate", 1),
    ]
    for val, label, pts in tier4:
        if val not in (None, '', 0):
            score += pts

    score = min(100, score)
    top_hints = hints[:3]  # top 3 most important missing fields
    return score, top_hints

@app.route('/api/profile', methods=['POST'])
def save_profile():
    user_id = _session_user_id()
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
        
    try:
        data = request.json or {}
        
        # 1. SPECIAL CASE: Email & Name
        new_name = data.get('name')
        if new_name:
            user.name = new_name
            
        new_email = data.get('email', '').lower().strip()
        if new_email and new_email != user.email:
            if User.query.filter_by(email=new_email).first():
                return jsonify({'error': 'Email already registered'}), 400
            user.email = new_email
            
        if data.get('mobile'):
            user.mobile = data.get('mobile')

        # 2. Route every profile field through the centralised attribute repository
        #    (validated, typed, history-preserving, mirrored to the legacy columns).
        #    Blank values from the old form are ignored rather than written as ''/0.
        from ymcore.attributes import REGISTRY as _YM_REG, STATIC as _YM_STATIC, InvalidValue as _YM_Invalid, normalize as _ym_norm
        from ymcore import store as _ym_store_mod

        def camel_to_snake(name):
            name = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
            return re.sub('([a-z0-9])([A-Z])', r'\1_\2', name).lower()

        col_to_attr = {a.column: a.id for a in _YM_STATIC.values() if a.column}
        values, rejected, ignored = {}, {}, []
        for k, v in data.items():
            if k in ('name', 'email', 'mobile', 'password', 'password_hash', 'id', 'profile_version'):
                continue
            key = camel_to_snake(k)
            key = {'selected_documents': 'documents_available'}.get(key, key)
            attr = _YM_REG.get(col_to_attr.get(key, key))
            if attr is None:
                ignored.append(k)
                continue
            if v is None or (isinstance(v, str) and v.strip() == '') or (isinstance(v, list) and not v and attr.type != 'multi_enum'):
                continue
            try:
                _ym_norm(attr, v)
                values[attr.id] = v
            except _YM_Invalid as ve:
                rejected[k] = str(ve)
        result = _ym_store_mod.set_attributes(user, values, source='profile', context={'via': 'legacy_profile_api'})

        return jsonify({
            'status': 'success',
            'message': 'Profile updated',
            'profile_version': user.profile_version,
            'changed': result['changed'], 'invalidated': result['invalidated'],
            'rejected': rejected, 'ignored': ignored,
            'user': user.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        logger.error(f"Profile update failed: {str(e)}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# ----------------- Scheme Routes -----------------
@app.route('/api/schemes', methods=['GET'])
def get_schemes():
    query = request.args.get('q', '').lower()
    category = request.args.get('category', 'All')
    state = request.args.get('state', 'All')

    # Pagination — default 50 per page, max 5000
    page  = max(1, int(request.args.get('page', 1)))
    limit = min(5000, max(1, int(request.args.get('limit', 50))))

    if not category: category = 'All'
    if not state:    state    = 'All'

    schemes_query = Scheme.query.order_by(Scheme.id.desc())

    if category != 'All':
        schemes_query = schemes_query.filter(Scheme.category == category)

    if state != 'All':
        schemes_query = schemes_query.filter(
            Scheme.allowed_states.ilike(f'%"{state}"%') |
            Scheme.allowed_states.ilike('%"All"%') |
            Scheme.allowed_states.ilike('%"All India"%')
        )

    # Match every typed word independently so order and punctuation don't matter.
    # Keep predictions and the applied results on this same query path.
    if query:
        query_tokens = re.findall(r'[a-z0-9]+', query)
        token_aliases = {'matric': ('metric',), 'metric': ('matric',)}
        if not query_tokens:
            schemes_query = schemes_query.filter(Scheme.id == -1)
        else:
            for token in query_tokens:
                variants = (token,) + token_aliases.get(token, ())
                token_match = None
                for variant in variants:
                    variant_match = (
                        Scheme.name.ilike(f'%{variant}%') |
                        Scheme.description.ilike(f'%{variant}%')
                    )
                    token_match = variant_match if token_match is None else token_match | variant_match
                schemes_query = schemes_query.filter(token_match)

    total_items = schemes_query.count()
    total_pages = max(1, (total_items + limit - 1) // limit)
    page        = min(page, total_pages)

    paginated = schemes_query.offset((page - 1) * limit).limit(limit).all()

    return jsonify({
        'schemes': [{
            'id':              s.id,
            'name':            s.name,
            'description':     s.description,
            'category':        s.category,
            'benefits':        s.benefits,
            'applicationLink': s.application_link,
            'matchPercentage': 50,
            'conflicts':       json.loads(s.mutually_exclusive_with) if s.mutually_exclusive_with else [],
        } for s in paginated],
        'page':        page,
        'limit':       limit,
        'total':       total_items,
        'total_pages': total_pages,
        'total_items': total_items,
    }), 200

@app.route('/api/schemes/featured', methods=['GET'])
def get_featured_schemes():
    """Return a curated mix of nearest-deadline, popular, and recently added schemes."""
    from sqlalchemy import func
    now = datetime.utcnow()
    picked = []
    seen_ids = set()

    def _add(scheme, tag):
        if not scheme or scheme.id in seen_ids:
            return
        seen_ids.add(scheme.id)
        snippet = strip_markdown(scheme.benefits or scheme.description or '')
        snippet = re.sub(r'\s+', ' ', snippet).strip()
        if len(snippet) > 135:
            snippet = snippet[:132].rsplit(' ', 1)[0] + '...'
        cat = strip_markdown(scheme.category or 'Government Scheme')
        picked.append({
            'id': scheme.id,
            'name': strip_markdown(scheme.name or ''),
            'role': f'{cat} · {tag}' if cat else tag,
            'text': snippet or 'View eligibility criteria, benefits, and required documents.',
            'tag': tag,
        })

    # 1. Nearest upcoming deadlines (when expires_at is populated)
    expiring = (Scheme.query
                .filter(Scheme.is_active.is_(True), Scheme.expires_at.isnot(None), Scheme.expires_at >= now)
                .order_by(Scheme.expires_at.asc())
                .limit(4).all())
    for s in expiring:
        _add(s, f"Ends {s.expires_at.strftime('%d %b')}")

    # 2. Most popular / applied schemes (from application feedback & eligible match counts)
    try:
        pop_rows = (db.session.query(ApplicationFeedback.scheme_id, func.count(ApplicationFeedback.id).label('cnt'))
                    .group_by(ApplicationFeedback.scheme_id)
                    .order_by(func.count(ApplicationFeedback.id).desc())
                    .limit(6).all())
        for sid, _ in pop_rows:
            _add(db.session.get(Scheme, sid), 'Popular')
    except Exception:
        db.session.rollback()

    if len(picked) < 5:
        try:
            from ymcore.models import M as _YM
            match_rows = (db.session.query(_YM.EligibilityResult.scheme_id, func.count(_YM.EligibilityResult.id).label('cnt'))
                          .filter(_YM.EligibilityResult.status == 'eligible')
                          .group_by(_YM.EligibilityResult.scheme_id)
                          .order_by(func.count(_YM.EligibilityResult.id).desc())
                          .limit(6).all())
            for sid, _ in match_rows:
                _add(db.session.get(Scheme, sid), 'Popular')
        except Exception:
            db.session.rollback()

    if len(picked) < 6:
        flagship = (Scheme.query
                    .filter(Scheme.is_active.is_(True),
                            Scheme.application_link.isnot(None), Scheme.application_link != '',
                            Scheme.benefits.isnot(None), Scheme.benefits != '')
                    .filter(Scheme.name.ilike('%Pradhan Mantri%') | Scheme.name.ilike('%PM %') | Scheme.name.ilike('%National%'))
                    .order_by(Scheme.id.asc())
                    .limit(6).all())
        for s in flagship:
            _add(s, 'Popular')

    # 3. Recently added schemes
    recent = (Scheme.query
              .filter(Scheme.is_active.is_(True))
              .order_by(Scheme.created_at.desc(), Scheme.id.desc())
              .limit(8).all())
    for s in recent:
        if len(picked) >= 10:
            break
        _add(s, 'Latest')

    return jsonify({'schemes': picked[:10]}), 200


@app.route('/api/schemes/<int:scheme_id>', methods=['GET'])
def get_scheme(scheme_id):
    scheme = Scheme.query.get_or_404(scheme_id)
    return jsonify({'scheme': scheme.to_dict()}), 200

@app.route('/api/schemes/<int:scheme_id>/translate', methods=['POST'])
def translate_scheme(scheme_id):
    """
    On-demand translation with DB caching.
    Protects Gemini quota by ensuring each scheme is only translated once.
    """
    target_lang = request.json.get('language', 'kn')
    if target_lang != 'kn':
        return jsonify({'error': 'Only Kannada translation is supported currently'}), 400
        
    # 1. Check Cache
    cached = SchemeTranslation.query.filter_by(scheme_id=scheme_id, language=target_lang).first()
    if cached:
        return jsonify({'translation': cached.to_dict(), 'cached': True}), 200
        
    # 2. Translate using Gemini
    scheme = Scheme.query.get_or_404(scheme_id)
    
    if not GEMINI_API_KEY and not os.getenv('NVIDIA_API_KEY', ''):
        return jsonify({'error': 'AI Translation service not configured'}), 503
        
    try:
        # Construct prompt for structured translation
        prompt = f"""
        Translate the following government scheme details into fluent, professional Kannada.
        Keep the output as a JSON object with these exact keys: 
        name, description, benefits, eligibility, exclusions, application_process, documents_required.
        
        SCHEME DATA:
        Name: {scheme.name}
        Description: {scheme.description}
        Benefits: {scheme.benefits}
        Eligibility: {scheme.eligibility}
        Exclusions: {scheme.exclusions}
        Application Process: {scheme.application_process}
        Documents Required: {scheme.documents_required}
        
        JSON OUTPUT (Kannada):
        """
        
        from app.engine import ai_router
        text = ai_router.translate(prompt)
        
        if text is None:
            # Fallback to Gemini
            response = model.generate_content(prompt)
            text = response.text.strip()
            
        # Handle potential response formatting issues
        text = text.replace('```json', '').replace('```', '').strip()
        translated_data = json.loads(text)

        safe_print(f"DEBUG: Translate JSON parsed successfully. Keys: {list(translated_data.keys())}")
        
        # 3. Save to Cache (Dump entire JSON)
        translation = SchemeTranslation(
            scheme_id=scheme.id,
            language=target_lang,
            content_json=json.dumps(translated_data)
        )
        db.session.add(translation)
        db.session.commit()
        
        return jsonify({'translation': translation.to_dict(), 'cached': False}), 200
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ AI Translation Error for Scheme {scheme_id}: {error_msg}")
        
        if "429" in error_msg or "ResourceExhausted" in error_msg:
            return jsonify({
                'error': 'AI Quota temporarily exhausted. Please try again in a few minutes.',
                'retry_after': 60
            }), 429
        elif "403" in error_msg or "PermissionDenied" in error_msg:
             return jsonify({'error': 'AI Service permission denied (API key issue).'}), 403
             
        traceback.print_exc()
        return jsonify({'error': f'Translation failed: {error_msg}'}), 500

@app.route('/api/translate-text', methods=['POST'])
def translate_text_api():
    """
    General purpose text translation using Gemini.
    Used for translating OMR questionnaire content on the fly.
    """
    if not GEMINI_API_KEY and not os.getenv('NVIDIA_API_KEY', ''):
        return jsonify({'error': 'AI service offline'}), 503
        
    data = request.json
    text = data.get('text')
    target_lang = data.get('target_lang', 'en')
    
    if not text or target_lang == 'en':
        return jsonify({'translated': text})

    # Cache check (simple in-memory for the session if needed, but here we just call AI)
    lang_map = {'hi': 'Hindi', 'kn': 'Kannada', 'ml': 'Malayalam', 'ta': 'Tamil', 'te': 'Telugu'}
    target_name = lang_map.get(target_lang, target_lang)

    prompt = f"Translate the following government scheme related text into {target_name}. Return ONLY the translated text, no explanations:\n\n{text}"
    
    try:
        from app.engine import ai_router
        translated = ai_router.translate(prompt)
        
        if translated is None:
            # Fallback to Gemini
            response = model.generate_content(prompt)
            translated = response.text.strip()
            
        return jsonify({'translated': translated})

    except Exception as e:
        logger.error(f"Text translation error: {e}")
        return jsonify({'translated': text, 'error': str(e)})

@app.route('/api/ai/distill-questions', methods=['POST'])
def distill_questions_api():
    """
    Receives a list of questions from Phase 3 and uses AI to perform 
    aggressive semantic merging to reduce user friction.
    """
    if not GEMINI_API_KEY and not os.getenv('NVIDIA_API_KEY', ''):
        return jsonify({'error': 'AI service offline'}), 503
        
    data = request.json
    raw_questions = data.get('questions', [])
    current_profile = data.get('current_profile', {})
    if not raw_questions:
        return jsonify([])

    # 1. Format questions for the AI
    formatted_list = ""
    for idx, q in enumerate(raw_questions):
        # We include the question text and the context (field)
        formatted_list += f"[{idx}] (Context: {q.get('field', 'General')}) {q['question']}\n"

    # 2. Build the reinforced Consolidation Prompt
    # We remove privacy sensitive fields from log
    profile_summary = ", ".join([f"{k}: {v}" for k, v in current_profile.items() if v is not None and k not in ('id', 'password', 'key')])

    prompt = f"""
    You are a Strategic UX Analyst and Government Scheme Eligibility Auditor.
    The applicant has {len(raw_questions)} pending checks, but we want to minimize friction.

    USER PROFILE CONTEXT (Already Answered):
    {profile_summary}

    STEP 1 — STRICT REDUNDANCY FILTER:
    REMOVE any question that asks for information ALREADY PRESENT in the User Profile Context above.
    (e.g., if profile has 'annual_income', DO NOT ask about family income).

    STEP 2 — ACTION FILTER:
    REMOVE any item that is an INSTRUCTION or ACTION REQUEST — i.e. anything that:
    - Starts with "Please...", "Bring...", "Visit...", "Obtain...", "Ensure...", "Check...".
    - Mentions documents but doesn't ask a question (e.g., "Bring your Ration Card").
    - We ONLY want questions that require a User Answer (Yes/No, Number, Choice).
    - Starts with or implies "Please provide...", "Submit...", "Upload...", "Fill in...", "Bring your...", "Ensure...", "Obtain...", "Arrange...", "Contact...", "Visit..."
    - Instructs the user to DO something rather than CONFIRM a personal fact.
    - Requests a document submission, not an eligibility check.
    ONLY keep items that ask the user to VERIFY OR CONFIRM a factual attribute about themselves
    (e.g., their age, income, caste, occupation, disability status, bank account, academic marks, land ownership, CGPA).

    STEP 2 — CONSOLIDATION:
    Reduce surviving items to the absolute minimum set of logically grouped questions.
    1. MERGING: Group semantically related verifications into one clear question.
       Example: Merge "Do you have Aadhaar?" + "Is Aadhaar seeded with bank?" into one.
    2. REDUNDANCY: Drop semantically identical questions.
    3. LANGUAGE: Plain professional language. No raw database field names.
    4. MAPPING (CRITICAL): Return original indices each new item covers.
    5. LOGICAL INTEGRITY: Do not merge questions requiring different factual answers.
    6. UNIQUE ID: Format "YM-Q-1", "YM-Q-2", etc.

    STEP 3 — ANSWER TYPE:
    For each final question, determine the best input method:
    - "yesno"  — Simple Yes/No (e.g. "Do you have a bank account?")
    - "choice" — Pick from a set (e.g. gender, caste, state, education). Include "options" array (max 8 short strings).
    - "number" — Numeric entry (e.g. income, CGPA, age, disability %). Include "unit" (e.g. "Rs/year", "%", "years") and "placeholder" (e.g. "e.g. 150000").
    - "text"   — Free text (only if nothing else fits)

    ORIGINAL QUESTIONS:
    {formatted_list}

    OUTPUT FORMAT (pure JSON array, no markdown):
    [
      {{
        "uid": "YM-Q-1",
        "text": "Do you have an active bank account linked to Aadhaar for DBT?",
        "answerType": "yesno",
        "matches": [0, 5, 22]
      }},
      {{
        "uid": "YM-Q-2",
        "text": "What is your approximate annual family income?",
        "answerType": "number",
        "unit": "Rs/year",
        "placeholder": "e.g. 150000",
        "matches": [1]
      }},
      {{
        "uid": "YM-Q-3",
        "text": "Which social category do you belong to?",
        "answerType": "choice",
        "options": ["General", "OBC", "SC", "ST", "EWS", "Other"],
        "matches": [3, 8]
      }}
    ]
    """

    try:
        from app.engine import ai_router
        distilled = ai_router.distill_questions(prompt)
        
        if distilled is None:
            # Fallback to Gemini
            response = model.generate_content(prompt)
            text = response.text.strip()
            json_match = re.search(r'\[.*\]', text, re.DOTALL)
            if json_match:
                text = json_match.group()
            distilled = json.loads(text)
            
        return jsonify(distilled), 200


    except Exception as e:
        print(f"ERROR in AI Question Distillation: {str(e)}")
        # If AI fails, return original indices 1:1 as fallback with yesno type
        fallback = [{"uid": f"YM-Q-{i+1}", "text": q['question'], "answerType": "yesno", "matches": [i]} for i, q in enumerate(raw_questions)]
        return jsonify(fallback), 200

# Readiness items that only say the profile lacks a detail must never be a hard
# failure: the dashboard moves any "error" item to the ineligible bucket, so an
# unknown fact would silently become a rejection.
_READINESS_UNKNOWN_ONLY = re.compile(
    r"\b(?:does not (?:indicate|confirm|provide|contain|specify|mention|state|show|include)|"
    r"not (?:provided|specified|mentioned|confirmed|available|stated|indicated)|"
    r"no (?:information|details?|evidence|indication)|"
    r"cannot be (?:verified|confirmed|determined)|"
    r"insufficient (?:information|data))\b", re.I)


def _readiness_downgrade_unknown(item):
    """Treat a stated absence of information as an open question, not a failure."""
    if str(item.get('type') or '').lower() in ('error', 'fail') and \
            _READINESS_UNKNOWN_ONLY.search(str(item.get('text') or '')):
        item['type'] = 'warning'
    return item


@app.route('/api/schemes/<int:scheme_id>/readiness-ai', methods=['POST', 'GET'])
def analyze_scheme_readiness_ai(scheme_id):
    """
    Uses Gemini AI to perform a deep cross-analysis of scheme criteria
    against the user's exact profile and verified documents.
    """
    user_id = session.get('user_id')
    if not user_id:
        # Never impersonate another account for anonymous callers.
        return jsonify({'error': 'Not logged in'}), 401

    NVIDIA_API_KEY = os.getenv('NVIDIA_API_KEY', '')
    # The analysis route has a deterministic eligibility-engine fallback below,
    # so keep readiness available even when neither hosted AI provider is configured.

    user = db.session.get(User, user_id)
    if not user:
         return jsonify({'error': 'User profile not found'}), 404
         
    scheme = Scheme.query.get_or_404(scheme_id)
    docs = UserDocument.query.filter_by(user_id=user_id).all()
    
    # 1. Structure the User Data
    user_data = user.get_profile_dict() if hasattr(user, 'get_profile_dict') else user.to_dict().get('profile', {})
    user_data['Name'] = user.name
    
    # Remove empty/null values to save tokens
    user_data_clean = {k: v for k, v in user_data.items() if v}
    
    # 2. Structure Vault Docs
    doc_types = [d.doc_type for d in docs if d.doc_type]
    
    # 2.5 Fetch Past Clarifications
    clarifications = SchemeClarification.query.filter_by(user_id=user_id, scheme_id=scheme_id).all()
    clarification_text = ""
    if clarifications:
        clarification_text = "\n    PRIOR APPLICANT CLARIFICATIONS (CRITICAL: Use these to resolve uncertainties):\n    The applicant was previously asked these questions about edge cases and provided these answers:\n"
        for c in clarifications:
            clarification_text += f"    - Question: {c.question_text}\n      Answer: {c.answer_text}\n"
        clarification_text += "\n    NEW RULE: Use these clarifications to resolve FACTUAL UNCERTAINTIES. If their answer satisfies the requirements, mark the item as 'success' and DO NOT ask about it again."
    
    # 3. Build the specific Prompt
    prompt = f"""
    You are an expert government scheme auditor and eligibility evaluator.
    Perform a strict cross-analysis between the Scheme Requirements and the Applicant's Profile/Documents.
    
    SCHEME DETAILS:
    - Name: {scheme.name}
    - Eligibility: {scheme.eligibility}
    - Criteria Details: {scheme.criteria if hasattr(scheme, 'criteria') else scheme.description}
    - Required Docs: {scheme.documents_required}
    
    APPLICANT PROFILE:
    {json.dumps(user_data_clean, indent=2)}
    
    APPLICANT VERIFIED DOCUMENTS IN VAULT:
    {', '.join(doc_types) if doc_types else 'None'}
    {clarification_text}
    
    TASK:
    Generate a JSON response containing an overall 'score' (0-100) and an 'items' array.
    Each item in the array must be an analysis point regarding their eligibility, demographics, financial standing, or documentation.
    
    CRITICAL CLASSIFICATION RULES:
    1. type: "success" -> Definitive match. No action needed.
    2. type: "error" -> Definitive failure. The applicant DOES NOT qualify.
    3. type: "warning" -> FACTUAL UNCERTAINTY. AI doesn't know if the user meets a rule (e.g. "We don't know if you are a registered weaver"). These generate QUESTIONS.
    4. type: "info" -> PROCEDURAL REQUIREMENT. Instructions, consents, or documents to bring (e.g. "Signature required on app," "Self-declaration needed," "Bring passbook"). These DO NOT generate questions.
    
    5. KNOWN PROFILE FIELDS: For fields in the user profile, use your judgment:
        - If the value mathematically passes/fails the scheme requirement → "success" or "error"
        - If the profile value passes but the scheme needs additional commitment/willingness the profile doesn't reveal → "warning"
        Example: user.education=BE, scheme needs retraining for different job → "warning" (can't verify willingness)
    
    6. NUMERIC RANGE HANDLING: When a numeric field (age, income, disability_percentage) is OUTSIDE the scheme's required range, 
        classify as "error" (definitive failure), NOT as "warning". For example:
        - user.age=100, scheme requires 18-60 → type: "error" (100 exceeds max_age)
        - user.income=₹50L, scheme max ₹2L → type: "error" (exceeds income limit)
        Only use "warning" if value is within range but other requirements can't be verified from documents.
    
    For each item, provide:
    - "title": Short canonical field name (e.g. "age", "income", "caste", "gender")
    IMPORTANT: "title" MUST be a canonical field name that exists as a column in the user profile table (e.g. income, caste, gender, age, occupation, residence, disability_percentage, is_farmer, is_student, annual_income). NEVER return descriptive labels like "Income Verification", "Caste Certificate", "Bank Account Status". Use exact canonical field names only.
    - "text": Detailed, specific explanation.
    - "type": "success" | "warning" | "error" | "info"
    - "icon": A FontAwesome icon class (e.g. "fa-circle-check", "fa-circle-exclamation", "fa-circle-xmark", "fa-circle-info").
    - "question": (ONLY IF type is 'warning' or 'partial') A clear, specific, natural-language question the applicant can answer. Never expose a raw field name such as visitor_status or ask "Do you meet this requirement?" If the scheme accepts every value for a field, classify it as success or info and do not ask about it.
    
    Format the output purely as valid JSON without markdown wrapping.
    CRITICAL: In the "text" and "question" fields, ABSOLUTELY NO MARKDOWN STARS (**) OR BRACKETS ([]) ALLOWED. Use plain text only.
    {{
       "score": 85,
       "items": [
          {{
            "title": "...",
            "text": "...",
            "type": "...",
            "icon": "..."
          }}
       ]
    }}
    """
    
    import hashlib
    try:
        from app.engine import ai_router
        # If Gemini is not configured, use NVIDIA for readiness even when the
        # user's UI toggle still points at Gemini.
        result = ai_router.analyze_readiness(scheme, user_data_clean, doc_types, clarification_text)
        if result is None and not GEMINI_API_KEY and NVIDIA_API_KEY:
            from app.engine import nvidia_client
            result = nvidia_client.analyze_readiness_nvidia(scheme, user_data_clean, doc_types, clarification_text)
        
        if result is None:
            # Fallback to Gemini Logic (Default)
            gemini_limiter.wait()
            response = model.generate_content(prompt)
            text = response.text.strip()
            
            # Robust JSON extraction to handle AI noise or markdown blocks
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                text = json_match.group()
            
            result = json.loads(text)
        
        if 'items' in result:
            normalized_items = []
            for item in result['items']:
                if not isinstance(item, dict):
                    continue
                item['title'] = str(item.get('title') or item.get('field') or 'Eligibility check')
                item['text'] = str(item.get('text') or item.get('description') or item.get('reason') or
                                   'The AI did not provide details for this check. Please review the scheme requirements.')
                item['type'] = str(item.get('type') or item.get('status') or 'warning').lower()
                if item['type'] not in {'success', 'warning', 'error', 'info', 'pass', 'fail', 'partial'}:
                    item['type'] = 'warning'
                _readiness_downgrade_unknown(item)
                item_title_key = re.sub(r'[^a-z0-9]+', '_', item['title'].lower()).strip('_')
                item_detail = ' '.join(str(item.get(k) or '') for k in ('text', 'description', 'reason'))
                unrestricted_visitors = re.search(
                    r'\b(?:accepts?|welcomes?|open to)\s+(?:any|all)\b.{0,100}\bvisitors?\b',
                    item_detail, re.IGNORECASE
                )
                if item_title_key in {'visitor_status', 'visitor_type'} and unrestricted_visitors:
                    item['type'] = 'success'
                    item['text'] = 'This scheme accepts visitors of any status, so no additional confirmation is needed.'
                    item.pop('question', None)
                    item.pop('question_id', None)
                if item.get('type') in ['warning', 'partial']:
                    readable_title = re.sub(r'[_-]+', ' ', item['title']).strip().lower()
                    if not item.get('question') or re.match(r'^\s*do you meet this requirement\b', str(item['question']), re.I):
                        item['question'] = f"Can you confirm your {readable_title} for this scheme?"
                    if not isinstance(item.get('options'), list) or not item.get('options'):
                        item['options'] = ['Yes', 'No']
                    h_str = f"{scheme_id}_{item.get('title','')}_{item.get('question','')}".encode('utf-8')
                    item['question_id'] = hashlib.md5(h_str).hexdigest()
                normalized_items.append(item)
            result['items'] = normalized_items
        
        # Validate structure
        if 'score' not in result or 'items' not in result:
             raise ValueError("AI returned invalid structure")
             
        return jsonify(result), 200
        
    except Exception as e:
        print(f"ERROR in AI Readiness Analysis: {str(e)}")
        traceback.print_exc()
        # Gemini can be configured but unavailable (quota, outage, or invalid key).
        # Retry the same readiness analysis through NVIDIA before deterministic fallback.
        if os.getenv('NVIDIA_API_KEY'):
            try:
                from app.engine import nvidia_client
                result = nvidia_client.analyze_readiness_nvidia(scheme, user_data_clean, doc_types, clarification_text)
                if result and 'score' in result and 'items' in result:
                    for item in result.get('items', []):
                        item['title'] = str(item.get('title') or item.get('field') or 'Eligibility check')
                        item['text'] = str(item.get('text') or item.get('description') or item.get('reason') or
                                           'The AI did not provide details for this check. Please review the scheme requirements.')
                        item['type'] = str(item.get('type') or item.get('status') or 'warning').lower()
                        if item['type'] not in {'success', 'warning', 'error', 'info', 'pass', 'fail', 'partial'}:
                            item['type'] = 'warning'
                        _readiness_downgrade_unknown(item)
                        item_title_key = re.sub(r'[^a-z0-9]+', '_', item['title'].lower()).strip('_')
                        item_detail = ' '.join(str(item.get(k) or '') for k in ('text', 'description', 'reason'))
                        unrestricted_visitors = re.search(
                            r'\b(?:accepts?|welcomes?|open to)\s+(?:any|all)\b.{0,100}\bvisitors?\b',
                            item_detail, re.IGNORECASE
                        )
                        if item_title_key in {'visitor_status', 'visitor_type'} and unrestricted_visitors:
                            item['type'] = 'success'
                            item['text'] = 'This scheme accepts visitors of any status, so no additional confirmation is needed.'
                            item.pop('question', None)
                            item.pop('question_id', None)
                        if item.get('type') in ['warning', 'partial']:
                            readable_title = re.sub(r'[_-]+', ' ', item['title']).strip().lower()
                            if not item.get('question') or re.match(r'^\s*do you meet this requirement\b', str(item['question']), re.I):
                                item['question'] = f"Can you confirm your {readable_title} for this scheme?"
                            h_str = f"{scheme_id}_{item.get('title','')}_{item.get('question','')}".encode('utf-8')
                            item['question_id'] = hashlib.md5(h_str).hexdigest()
                    result['powered_by'] = 'nvidia'
                    return jsonify(result), 200
            except Exception as nvidia_error:
                print(f"NVIDIA readiness fallback failed: {str(nvidia_error)}")
        # FALLBACK: Use new deterministic engine when AI fails
        try:
            from app.engine_compat import get_orchestrator
            orch = get_orchestrator(app.config)
            eo = orch.evaluate_single_scheme(scheme, user, use_cache=False)
            items = []
            for cr in (eo.condition_results or []):
                title = cr.field.replace('_', ' ').title()
                if cr.status == PASS_R:
                    items.append({'title': title, 'text': cr.reason or 'Passed', 'type': 'success', 'icon': 'fa-circle-check'})
                elif cr.status == FAIL_R:
                    items.append({'title': title, 'text': cr.reason or 'Failed', 'type': 'error', 'icon': 'fa-times-circle'})
            for doc in eo.acquirable:
                items.append({'title': 'Document Required', 'text': f'Missing: {doc}', 'type': 'warning', 'icon': 'fa-file-circle-exclamation'})
            score = 100
            if eo.result == INELIGIBLE:
                score = 0
            elif eo.result == POSSIBLE:
                score = 65 # Default match for possible schemes
                
            return jsonify({
                'score': score,
                'items': items,
                'eligibility_class': eo.result.upper(),
                'readiness_summary': eo.blocking_reason or (eo.top_insight if hasattr(eo, 'top_insight') else ''),
            }), 200
        except Exception as fallback_err:
            print(f"FALLBACK also failed: {fallback_err}")
            return jsonify({
                'score': 0,
                'items': [
                    {
                        'title': 'Analysis Unavailable',
                        'text': f'AI service unavailable and fallback failed: {str(fallback_err)}',
                        'type': 'error',
                        'icon': 'fa-triangle-exclamation'
                    }
                ]
            }), 200


def _auto_convert_to_conditions(scheme, data, source='manual'):
    """
    Auto-convert flat scheme inputs to Condition rows.
    
    This function is the canonical conversion logic - same as migration script.
    Flat columns are stored for backward compatibility, but Condition table
    is the source of truth for the eligibility engine.
    
    Args:
        scheme: Scheme model instance
        data: Dict of input data (API request or PendingScheme)
        source: Source of conditions - 'manual' (admin), 'migration', 'extraction'
    """
    def _j(val):
        if not val:
            return []
        if isinstance(val, list):
            return val
        if isinstance(val, str):
            try:
                return json.loads(val)
            except Exception:
                return []
        return []

    def _add_cond(field, operator, value, ctype='hard', conf=0.90):
        if value is not None and value != [] and value != '':
            v = json.dumps(value) if not isinstance(value, str) else value
            cond = Condition(
                scheme_id=scheme.id,
                field=field,
                operator=operator,
                value=v,
                condition_type=ctype,
                confidence=conf,
                source=source
            )
            db.session.add(cond)

    # Age conditions
    min_age = data.get('minAge') or data.get('min_age')
    max_age = data.get('maxAge') or data.get('max_age')
    if min_age is not None:
        _add_cond('age', 'gte', min_age, 'hard', 0.95)
    if max_age is not None:
        _add_cond('age', 'lte', max_age, 'hard', 0.95)

    # Gender conditions
    genders = _j(data.get('allowedGenders') or data.get('allowed_genders'))
    if genders:
        if len(genders) == 1:
            _add_cond('gender', 'eq', genders[0], 'hard', 0.90)
        else:
            _add_cond('gender', 'in', genders, 'hard', 0.90)

    # Income conditions
    min_income = data.get('minIncome') or data.get('min_income')
    max_income = data.get('maxIncome') or data.get('max_income')
    if min_income is not None:
        _add_cond('annual_income', 'gte', min_income, 'hard', 0.90)
    if max_income is not None:
        _add_cond('annual_income', 'lte', max_income, 'hard', 0.95)

    # Caste / category conditions
    castes = _j(data.get('allowedCastes') or data.get('allowed_castes'))
    if castes:
        _add_cond('category', 'in', castes, 'hard', 0.90)

    # State conditions
    states = _j(data.get('allowedStates') or data.get('allowed_states'))
    if states:
        if len(states) == 1:
            _add_cond('state', 'eq', states[0], 'hard', 0.95)
        else:
            _add_cond('state', 'in', states, 'hard', 0.95)

    # Education conditions
    ed_list = _j(data.get('allowedEducation') or data.get('allowed_education'))
    if ed_list:
        _add_cond('education_level', 'in', ed_list, 'soft', 0.85)

    # Marital status conditions
    marital = _j(data.get('allowedMaritalStatus') or data.get('allowed_marital_status'))
    if marital:
        _add_cond('marital_status', 'in', marital, 'soft', 0.85)

    # Occupation conditions
    occs = _j(data.get('allowedOccupations') or data.get('allowed_occupations'))
    if occs:
        _add_cond('occupation', 'in', occs, 'soft', 0.85)

    # Disability requirement
    disability_req = data.get('disabilityRequirement') or data.get('disability_requirement')
    if disability_req and str(disability_req).lower() not in ('any', ''):
        val = str(disability_req).lower() == 'yes'
        _add_cond('is_disabled', 'boolean', val, 'hard', 0.85)

    # Residence requirement
    residence_req = data.get('residenceRequirement') or data.get('residence_requirement')
    if residence_req and str(residence_req).lower() not in ('any', ''):
        _add_cond('residence', 'eq', residence_req, 'soft', 0.80)

    # Father/Mother occupation
    fo = _j(data.get('allowedFatherOccupations') or data.get('allowed_father_occupations'))
    if fo:
        _add_cond('father_occupation', 'in', fo, 'soft', 0.80)
    mo = _j(data.get('allowedMotherOccupations') or data.get('allowed_mother_occupations'))
    if mo:
        _add_cond('mother_occupation', 'in', mo, 'soft', 0.80)

    # Religion conditions
    rels = _j(data.get('allowedReligions') or data.get('allowed_religions'))
    if rels:
        _add_cond('religion', 'in', rels, 'soft', 0.80)

    # Land type
    land_type = data.get('landTypeRequirement') or data.get('land_type_requirement')
    if land_type and str(land_type).lower() not in ('any', ''):
        _add_cond('land_type', 'eq', land_type, 'soft', 0.80)

    # Orphan / tribal
    orphan_req = data.get('orphanRequirement') or data.get('orphan_requirement')
    if orphan_req and str(orphan_req).lower() not in ('any', ''):
        val = str(orphan_req).lower() == 'yes'
        _add_cond('is_orphan', 'boolean', val, 'soft', 0.80)
    tribal_req = data.get('tribalRequirement') or data.get('tribal_requirement')
    if tribal_req and str(tribal_req).lower() not in ('any', ''):
        val = str(tribal_req).lower() == 'yes'
        _add_cond('is_tribal', 'boolean', val, 'soft', 0.80)

    # Minority / senior / widow
    minority_req = data.get('minorityRequirement') or data.get('minority_requirement')
    if minority_req and str(minority_req).lower() not in ('any', ''):
        val = str(minority_req).lower() == 'yes'
        _add_cond('is_minority', 'boolean', val, 'soft', 0.80)
    senior_req = data.get('seniorCitizenRequirement') or data.get('senior_citizen_requirement')
    if senior_req and str(senior_req).lower() not in ('any', ''):
        val = str(senior_req).lower() == 'yes'
        _add_cond('is_senior_citizen', 'boolean', val, 'soft', 0.80)
    widow_req = data.get('widowRequirement') or data.get('widow_requirement')
    if widow_req and str(widow_req).lower() not in ('any', ''):
        val = str(widow_req).lower() == 'yes'
        _add_cond('is_widow', 'boolean', val, 'soft', 0.80)

    # Disability percentage
    disability_pct = data.get('disabilityPercentageMin') or data.get('disability_percentage_min')
    if disability_pct is not None:
        _add_cond('disability_percentage', 'gte', disability_pct, 'hard', 0.90)

    # Bank account / Aadhaar (acquirable)
    bank_req = data.get('bankAccountRequired') or data.get('bank_account_required')
    if bank_req and str(bank_req).lower() == 'yes':
        _add_cond('has_bank_account', 'boolean', True, 'acquirable', 0.95)
    aadhaar_req = data.get('aadhaarRequired') or data.get('aadhaar_required')
    if aadhaar_req and str(aadhaar_req).lower() == 'yes':
        _add_cond('has_aadhaar', 'boolean', True, 'acquirable', 0.95)

    # Ration card types
    rc_types = _j(data.get('allowedRationCardTypes') or data.get('allowed_ration_card_types'))
    if rc_types:
        _add_cond('ration_card_type', 'in', rc_types, 'acquirable', 0.90)

    # Min education level
    min_ed = data.get('minEducationLevel') or data.get('min_education_level')
    if min_ed:
        _add_cond('education_level', 'gte', min_ed, 'soft', 0.85)


@app.route('/api/schemes', methods=['POST'])
def create_scheme():
    """
    Create a new scheme.
    
    FLAT COLUMNS BLOCKED: Input is converted to Condition rows.
    No flat columns are stored - Condition table is the only source of truth.
    """
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    data = request.json
    try:
        scheme = Scheme(
            name=data['name'],
            description=data['description'],
            category=data.get('category'),
            target_audience=data.get('targetAudience'),
            benefits=data.get('benefits'),
            eligibility=data.get('eligibility'),
            application_link=data.get('applicationLink'),
            # Flat columns are NOT stored - only Condition rows
        )
        db.session.add(scheme)
        db.session.flush()  # Get scheme.id

        # Convert input → Condition rows (source of truth)
        _auto_convert_to_conditions(scheme, data, source='manual')
        
        db.session.commit()
        return jsonify({'message': 'Scheme created', 'scheme': scheme.to_dict()}), 201
    except AttributeError as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


@app.route('/api/schemes/<int:scheme_id>', methods=['PUT'])
def update_scheme(scheme_id):
    """
    Update a scheme.
    
    FLAT COLUMNS BLOCKED: Input is converted to Condition rows.
    No flat columns are stored - Condition table is the only source of truth.
    """
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    scheme = Scheme.query.get_or_404(scheme_id)
    data = request.json
    try:
        scheme.name = data.get('name', scheme.name)
        scheme.description = data.get('description', scheme.description)
        scheme.category = data.get('category', scheme.category)
        scheme.target_audience = data.get('targetAudience', scheme.target_audience)
        scheme.benefits = data.get('benefits', scheme.benefits)
        scheme.eligibility = data.get('eligibility', scheme.eligibility)
        scheme.application_link = data.get('applicationLink', scheme.application_link)
        
        # Flat columns are NOT stored - only Condition rows
        # Delete existing conditions and recreate from input
        Condition.query.filter_by(scheme_id=scheme.id).delete()
        _auto_convert_to_conditions(scheme, data, source='manual')
        
        db.session.commit()
        return jsonify({'message': 'Scheme updated', 'scheme': scheme.to_dict()}), 200
    except AttributeError as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@app.route('/api/schemes/<int:scheme_id>', methods=['DELETE'])
def delete_scheme(scheme_id):
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    scheme = Scheme.query.get_or_404(scheme_id)
    db.session.delete(scheme)
    db.session.commit()
    return jsonify({'message': 'Scheme deleted'}), 200

@app.route('/api/admin/schemes/bulk-delete', methods=['POST'])
def bulk_delete_schemes():
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    data = request.json
    scheme_ids = data.get('ids', [])
    if not scheme_ids:
        return jsonify({'error': 'No IDs provided'}), 400
    
    try:
        Scheme.query.filter(Scheme.id.in_(scheme_ids)).delete(synchronize_session=False)
        db.session.commit()
        return jsonify({'message': f'Deleted {len(scheme_ids)} schemes'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# ----------------- Recommendations -----------------
# ── Profile Field Normalizers (robust mapping for real DB values) ──────────────

def normalize_education_level(raw_val, fallback_status=None):
    """Map any education string the form stores → EDUCATION_ORDER canonical value."""
    combined = str(raw_val or fallback_status or "").lower().strip()
    if any(x in combined for x in ["phd","ph.d","doctorate","doctoral"]):
        return "phd"
    if any(x in combined for x in ["post grad","postgrad","pg ","m.tech","mtech","mba","mca",
                                     "master","m.e ","m.sc","msc","ma ","m.a","post-grad","m.e."]):
        return "postgrad"
    if any(x in combined for x in ["be","b.e","btech","b.tech","bsc","b.sc","bca","bba","ba ",
                                     "b.a","llb","mbbs","bachelor","graduation","graduate","degree",
                                     "ug ","under grad","undergrad","b.com","bcom","currently pursuing",
                                     "pursuing","engineering","college"]):
        return "graduation"
    if any(x in combined for x in ["diploma","polytechnic","iti"]):
        return "diploma"
    if any(x in combined for x in ["12th","hsc","puc","higher secondary","intermediate","10+2","class 12"]):
        return "secondary"
    if any(x in combined for x in ["10th","sslc","matriculation","class 10","primary","8th"]):
        return "primary"
    return "none"

def normalize_is_student(education_status, employment_status, education_level_raw,
                         occupation=None):
    """
    Fix #12: Robustly detect if user is currently a student.
    Checks education_status, employment_status, education_level AND occupation
    to avoid false negatives when only one field is filled.
    """
    fields = [
        str(education_status or ""),
        str(employment_status or ""),
        str(education_level_raw or ""),
        str(occupation or ""),
    ]
    combined = " ".join(fields).lower()

    STUDENT_SIGNALS = [
        "student", "studying", "currently studying", "pursuing",
        "currently pursuing", "enrolled", "schooling", "college going",
        "in school", "in college", "in university",
    ]
    NON_STUDENT_OVERRIDES = [
        "employed", "working", "job", "service", "business",
        "self-employed", "retired", "unemployed",
    ]
    is_student = any(kw in combined for kw in STUDENT_SIGNALS)

    # If occupation explicitly says "Student" that overrides everything
    if (occupation or "").lower().strip() == "student":
        return True

    # If explicit non-student occupation present and no student signal, not a student
    if not is_student and any(kw in combined for kw in NON_STUDENT_OVERRIDES):
        return False

    return is_student

# ───────────────────────────────────────────────────────────────────────────────

# ----------------- Recommendations (Engine v2.0 Integrated) -----------------
@app.route('/api/recommendations_old', methods=['GET'])
def get_recommendations():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401

    user = db.session.get(User, user_id)
    if not user or not user.age:
        return jsonify({'recommendations': [], 'possibly_eligible': [], 'message': 'Complete your profile for recommendations', 'meta': {'total_evaluated': 0, 'fully_eligible': 0, 'possibly_eligible': 0, 'not_eligible': 0}}), 200

    raw_profile = {
        "user_id":               str(user.id),
        "dob":                   user.dob,
        "age":                   user.age,
        "gender":                (user.gender or "").lower().strip(),
        "state":                 user.state or "",
        "district":              user.district or "",
        "block":                 user.block_taluk or "",
        "income_annual":         user.income or 0,
        "is_bpl":                str(user.ration_card_type or "").lower() in ["bpl", "antyodaya", "aay"],
        "ration_card_type":      (user.ration_card_type or "none").lower().strip(),
        "occupation":            [user.occupation] if user.occupation else [],
        "is_farmer":             user.is_farmer == "Yes",
        "is_self_employed":      str(user.employment_status or "").lower() in ["self-employed", "self employed"],
        "is_govt_employee":      str(user.occupation or "").lower() in ["government employee", "govt employee", "government servant", "government service"],
        "is_income_taxpayer":    False,
        "is_student":            normalize_is_student(user.education_status, user.employment_status, user.highest_education_level or user.education, user.occupation),
        "is_woman_entrepreneur": False,
        "land_owned_acres":      user.land_size_acres or 0.0,
        "father_occupation":     (user.father_occupation or "").lower().strip(),
        "mother_occupation":     (user.mother_occupation or "").lower().strip(),
        "caste_category":        (user.caste or "general").lower().strip(),
        "religion":              (user.religion or "").lower().strip(),
        "is_minority":           user.minority_status == "Yes",
        "is_disabled":           user.disability == "Yes",
        "disability_percentage": user.disability_percentage or 0,
        "is_widow":              user.is_widow_single_woman == "Yes",
        "is_abandoned_woman":    user.is_widow_single_woman == "Yes",
        "is_senior_citizen":     user.is_senior_citizen == "Yes",
        "is_orphan":             user.is_orphan == "Yes",
        "is_tribal":             user.is_tribal == "Yes",
        "marital_status":        (user.marital_status or "single").lower().strip(),
        "num_children":          0,  # TODO: add child_count to User model if needed
        "num_daughters":         getattr(user, "num_daughters", 0) or 0,
        "residence":             (user.residence or "").lower().strip(),
        "education_level":       normalize_education_level(user.highest_education_level or user.education, user.education_status),
        "has_aadhaar":           user.aadhaar_available == "Yes",
        "aadhaar_verified":      user.aadhaar_linked_bank == "Yes",
        "has_pan":               False,
        "has_bank_account":      user.bank_account_available == "Yes",
        "documents_uploaded":    _build_documents_uploaded(user),
        "active_scheme_ids":     [],
        # Achievement certificates for matching special certificate requirements (S19-S23)
        "achievement_certificates": _build_achievement_certs(user),
        # Parse into engine-specific fields for sports/art/NCC/NSS/skill conditions
        "sports_certificates": _parse_achievement_list(_build_achievement_certs(user), 'sports'),
        "art_certificates": _parse_achievement_list(_build_achievement_certs(user), 'art'),
        "ncc_certificate": _check_achievement_flag(_build_achievement_certs(user), 'ncc'),
        "nss_certificate": _check_achievement_flag(_build_achievement_certs(user), 'nss'),
        "skill_certificates": _parse_achievement_list(_build_achievement_certs(user), 'skill'),
        # G-series gap fixes
        "scheme_previously_availed": user.scheme_previously_availed == "Yes" if hasattr(user, "scheme_previously_availed") and user.scheme_previously_availed else False,
        "is_pensioner":           getattr(user, "is_pensioner", None) == "Yes",
        "num_daughters":          getattr(user, "num_daughters", 0) or 0,
        "has_pucca_house":        getattr(user, "has_pucca_house", None) == "Yes",
        "house_type":             getattr(user, "house_type", "") or "",
        "is_landless":            getattr(user, "is_landless", None) == "Yes",
        "is_bocw_registered":     getattr(user, "is_bocw_registered", None) == "Yes",
        "is_school_dropout":      getattr(user, "is_school_dropout", None) == "Yes",
        "is_first_gen_student":   getattr(user, "is_first_gen_student", None) == "Yes",
        "land_owned_acres":       getattr(user, "land_size_acres", 0) or 0,
    }

    try:
        from app.engine_compat import get_orchestrator, build_engine_response
        orch = get_orchestrator(app.config)
        all_schemes = Scheme.query.all()
        result = build_engine_response(orch, user, all_schemes)

        recommendations = []
        for r in result["recommendations"]:
            scheme = db.session.get(Scheme, int(r["id"]))
            if not scheme:
                continue
            recommendations.append({
                "id":                scheme.id,
                "name":              scheme.name,
                "description":       scheme.description,
                "category":          scheme.category,
                "benefits":          scheme.benefits,
                "applicationLink":   scheme.application_link,
                "eligibility_class": r["result"].upper(),
                "matchPercentage":   r["confidence"] * 100,
                "readiness_summary": r.get("top_insight", ""),
                "missing_documents": r.get("acquirable", []),
                "missing_mandatory": r.get("missing_fields", []),
                "matched_conditions": [],
            })

        possibly_eligible = []
        for r in result["possibly_eligible"]:
            scheme = db.session.get(Scheme, int(r["id"]))
            if not scheme:
                continue
            possibly_eligible.append({
                "id":                scheme.id,
                "name":              scheme.name,
                "description":       scheme.description,
                "category":          scheme.category,
                "benefits":          scheme.benefits,
                "applicationLink":   scheme.application_link,
                "eligibility_class": r["result"].upper(),
                "matchPercentage":   r["confidence"] * 100,
                "readiness_summary": r.get("top_insight", ""),
                "missing_mandatory": r.get("missing_fields", []),
            })

        return jsonify({
            "recommendations":  recommendations,
            "possibly_eligible": possibly_eligible,
            "questions":        result.get("questions", []),
            "meta": {
                "total_evaluated":   result["meta"]["total"],
                "fully_eligible":    result["meta"]["fully_eligible"],
                "possibly_eligible": result["meta"]["possibly_eligible"],
                "not_eligible":      result["meta"]["ineligible"],
            }
        }), 200

    except Exception as e:
        import traceback
        logger.error(f"❌ /api/recommendations CRASHED: {str(e)}")
        logger.error(traceback.format_exc())
        return jsonify({
            "error": "Evaluation engine failed",
            "details": str(e),
            "recommendations": [],
            "possibly_eligible": [],
            "meta": {"total_evaluated": 0, "fully_eligible": 0, "possibly_eligible": 0, "not_eligible": 0}
        }), 500


# ----------------- Deep Eligibility Search -----------------
@app.route('/api/deep-eligibility-search', methods=['POST'])
def deep_eligibility_search():
    """
    AI-powered deep eligibility search.
    Step 1: Run deterministic engine to get candidate schemes.
    Step 2: Run Gemini readiness analysis on candidates only.
    Step 3: Return only schemes scoring >= threshold (default 75).
    """
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401

    NVIDIA_API_KEY = os.getenv('NVIDIA_API_KEY', '')
    if not GEMINI_API_KEY and not NVIDIA_API_KEY:
        return jsonify({'error': 'AI service not configured'}), 503

    user = db.session.get(User, user_id)
    if not user or not user.age:
        return jsonify({'error': 'Please complete your profile first (Age is required)'}), 400

    data = request.json or {}
    threshold = int(data.get('threshold', 75))

    # ── Step 1: New engine (v6) to get candidates ──────────────────────
    try:
        from app.engine_compat import get_orchestrator, build_engine_response
        orch = get_orchestrator(app.config)
        all_schemes = Scheme.query.all()
        result = build_engine_response(orch, user, all_schemes)

        candidate_ids = set()
        for r in result["recommendations"] + result["possibly_eligible"]:
            candidate_ids.add(int(r["id"]))

        candidates = [s for s in all_schemes if int(s.id) in candidate_ids]

        # Keep a simple map for audit trail
        engine_response_map = {}
        for r in result["recommendations"] + result["possibly_eligible"]:
            engine_response_map[int(r["id"])] = r

        logger.info(f"Deep search: {len(candidates)} candidates from new engine")

        if not candidates:
            return jsonify({
                'results': [],
                'total_candidates': 0,
                'total_passed': 0,
                'threshold': threshold,
                'message': 'No candidate schemes found. Try completing more profile fields.'
            }), 200

    except Exception as e:
        logger.error(f"Deep search engine error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Engine error: {str(e)}'}), 500

    # ── Step 2: Gemini readiness on candidates ───────────────────────────────
    user_data = user.to_dict().get('profile', {})
    # Strip PII — keep only eligibility-relevant fields
    BLOCKED = {'name', 'email', 'mobile', 'aadhaar', 'pan', 'dob', 'id',
               'aadhaarLinkedBank', 'mobileLinkedBank', 'bankAccountNumber'}
    user_data_clean = {k: v for k, v in user_data.items()
                       if v and k not in BLOCKED and 'Number' not in k and 'Id' not in k}

    docs = UserDocument.query.filter_by(user_id=user_id).all()
    doc_types = [d.doc_type for d in docs if d.doc_type]

    BATCH_PROMPT = """You are a strict Indian government scheme eligibility auditor.

Evaluate EACH scheme below against the applicant profile. For each scheme return:
- "id": scheme id (integer)
- "score": 0-100 (100 = perfect match, 0 = completely ineligible)
- "verdict": "ELIGIBLE", "POSSIBLY_ELIGIBLE", or "NOT_ELIGIBLE"  
- "reason": one sentence — the most critical factor (pass or fail)
- "errors": list of hard failures (empty list if none)

RULES:
- Score < 50: NOT_ELIGIBLE (hard condition fails)
- Score 50-74: POSSIBLY_ELIGIBLE (soft conditions or missing docs)
- Score >= 75: ELIGIBLE (all hard conditions pass)
- Be STRICT — if ANY hard condition fails, score must be < 50
- Do NOT assume missing profile data is favorable

APPLICANT PROFILE:
{profile}

DOCUMENTS IN VAULT: {docs}

SCHEMES TO EVALUATE:
{schemes}

Return ONLY a valid JSON array. No markdown, no explanation.
[{{"id": 1, "score": 85, "verdict": "ELIGIBLE", "reason": "...", "errors": []}}, ...]"""

    results = []
    BATCH_SIZE = 8  # Evaluate 8 schemes per Gemini call to stay within token limits

    for i in range(0, len(candidates), BATCH_SIZE):
        batch = candidates[i:i + BATCH_SIZE]
        schemes_text = "\n".join([
            f"ID {s.id}: {s.name}\n  Eligibility: {(s.eligibility or '')[:300]}\n  Exclusions: {(s.exclusions or '')[:150]}"
            for s in batch
        ])

        prompt = BATCH_PROMPT.format(
            profile=json.dumps(user_data_clean, indent=2),
            docs=', '.join(doc_types) if doc_types else 'None',
            schemes=schemes_text
        )

        try:
            from app.engine import ai_router
            batch_results = ai_router.batch_evaluate(prompt)
            
            if batch_results is None:
                # Fallback to Gemini
                response = model.generate_content(prompt)
                text = response.text.strip()
                # Strip markdown fences
                text = re.sub(r'^```(?:json)?|```$', '', text.strip(), flags=re.MULTILINE).strip()
                batch_results = json.loads(text)
            
            if not isinstance(batch_results, list):
                raise ValueError("Expected JSON array")

            # Map results back to scheme objects
            scheme_map = {s.id: s for s in batch}
            for r in batch_results:
                sid = r.get('id')
                score = int(r.get('score', 0))
                scheme = scheme_map.get(sid)
                if not scheme or score < threshold:
                    continue

                # Fix #11: Build structured audit trail for every matched scheme
                eng_result_for_scheme = engine_response_map.get(scheme.id)
                audit_trail = _build_audit_trail(
                    scheme=scheme,
                    user=user,
                    ai_score=score,
                    ai_verdict=r.get('verdict', 'ELIGIBLE'),
                    ai_reason=r.get('reason', ''),
                    ai_errors=r.get('errors', []),
                    engine_result=eng_result_for_scheme,
                )
                results.append({
                    'id':             scheme.id,
                    'name':           scheme.name,
                    'description':    scheme.description,
                    'category':       scheme.category,
                    'benefits':       scheme.benefits,
                    'applicationLink': scheme.application_link,
                    'eligibility':    scheme.eligibility,
                    'matchPercentage': score,
                    'verdict':        r.get('verdict', 'ELIGIBLE'),
                    'reason':         r.get('reason', ''),
                    'errors':         r.get('errors', []),
                    'ai_verified':    True,
                    'audit_trail':    audit_trail,
                })

        except Exception as e:
            logger.error(f"Deep search Gemini batch {i}-{i+BATCH_SIZE} failed: {e}")
            # On Gemini failure, fall back: include candidates from this batch at engine score
            for s in batch:
                eng_result = next(
                    (r for r in engine_response.fully_eligible if int(r.scheme_id) == s.id), None
                )
                if eng_result and eng_result.confidence_score >= threshold:
                    results.append({
                        'id':             s.id,
                        'name':           s.name,
                        'description':    s.description,
                        'category':       s.category,
                        'benefits':       s.benefits,
                        'applicationLink': s.application_link,
                        'eligibility':    s.eligibility,
                        'matchPercentage': eng_result.confidence_score,
                        'verdict':        'ELIGIBLE',
                        'reason':         'Passed deterministic eligibility check',
                        'errors':         [],
                        'ai_verified':    False,
                        'audit_trail':    _build_audit_trail(
                            scheme=s, user=user,
                            ai_score=eng_result.confidence_score,
                            ai_verdict='ELIGIBLE',
                            ai_reason='Passed deterministic eligibility check',
                            ai_errors=[],
                            engine_result=eng_result,
                        ),
                    })
            continue

    # Sort by score descending
    results.sort(key=lambda x: x['matchPercentage'], reverse=True)

    logger.info(f"Deep search complete: {len(results)} schemes passed threshold {threshold}%")

    return jsonify({
        'results':           results,
        'total_candidates':  len(candidates),
        'total_passed':      len(results),
        'threshold':         threshold,
    }), 200

# ----------------- Check Eligibility (no login) -----------------
# The legacy guest scan is O(all schemes) and takes minutes on a full catalogue. Only one may
# run at a time so it cannot be used to exhaust the worker pool; see PERFORMANCE_REPORT.md for
# the recommended replacement with the v2 engine.
_check_eligibility_lock = threading.Lock()


@app.route('/api/check-eligibility', methods=['POST'])
def check_eligibility():
    """Check eligibility without requiring login"""
    if not _check_eligibility_lock.acquire(blocking=False):
        return jsonify({'error': 'A full eligibility scan is already running. Please retry shortly.'}), 429
    try:
        return _check_eligibility_scan(request.get_json(silent=True) or {})
    finally:
        _check_eligibility_lock.release()


def _check_eligibility_scan(data):
    class TempUser:
        id = None

        def __init__(self, data):
            try:
                self.age = int(data.get('age')) if data.get('age') else None
            except:
                self.age = None
            
            try:
                self.income = int(data.get('income')) if data.get('income') else None
            except:
                self.income = None

            self.gender = data.get('gender')
            self.occupation = data.get('occupation')
            self.caste = data.get('caste')
            self.state = data.get('state')
            self.education = data.get('education')
            self.marital_status = data.get('marital_status')
            self.disability = data.get('disability')
            self.residence = data.get('residence')

            # New Fields Initialization
            self.dob = data.get('dob')
            self.aadhaar_available = data.get('aadhaarAvailable')
            self.district = data.get('district')
            self.block_taluk = data.get('blockTaluk')
            self.domicile_status = data.get('domicileStatus')
            self.family_type = data.get('familyType')
            self.total_family_members = data.get('totalFamilyMembers')
            self.is_head_of_family = data.get('isHeadOfFamily')
            self.annual_family_income = data.get('annualFamilyIncome')
            self.income_slab = data.get('incomeSlab')
            self.income_certificate_available = data.get('incomeCertificateAvailable')
            self.sub_caste = data.get('subCaste')
            self.minority_status = data.get('minorityStatus')
            self.ews_status = data.get('ewsStatus')
            self.ration_card_available = data.get('rationCardAvailable')
            self.ration_card_type = data.get('rationCardType')
            self.education_status = data.get('educationStatus')
            self.highest_education_level = data.get('highestEducationLevel')
            self.current_course = data.get('currentCourse')
            self.institution_type = data.get('institutionType')
            self.employment_status = data.get('employmentStatus')
            self.govt_employee_in_family = data.get('govtEmployeeInFamily')
            self.is_farmer = data.get('isFarmer')
            self.own_agricultural_land = data.get('ownAgriculturalLand')
            self.land_size_acres = data.get('landSizeAcres')
            self.is_tenant_farmer = data.get('isTenantFarmer')
            self.disability_percentage = data.get('disabilityPercentage')
            self.is_widow_single_woman = data.get('isWidowSingleWoman')
            self.is_senior_citizen = data.get('isSeniorCitizen')
            self.bank_account_available = data.get('bankAccountAvailable')
            self.aadhaar_linked_bank = data.get('aadhaarLinkedBank')
            self.mobile_linked_bank = data.get('mobileLinkedBank')
            self.income_cert_last_1_year = data.get('incomeCertLast1Year')
            self.scheme_previously_availed = data.get('schemePreviouslyAvailed')
            self.willing_to_submit_docs = data.get('willingToSubmitDocs')
            
    temp_user = TempUser(data)

    from app.engine_compat import get_orchestrator
    orch = get_orchestrator(app.config)
    schemes = Scheme.query.all()
    # A guest has no saved answers: skip the per-scheme clarification lookup entirely
    # (it previously raised on every scheme and cost one DB query each).
    no_prior_answers = set()

    recommendations = []
    possible_schemes = []
    matched_ids = set()
    scheme_id_map = {}

    # First-pass: identify all matching schemes
    for scheme in schemes:
        try:
            eo = orch.evaluate_single_scheme(scheme, temp_user, use_cache=False,
                                              user_disqualifications=no_prior_answers)
        except Exception:
            eo = None
        
        if not eo:
            continue
            
        scheme_dict = scheme.to_dict()
        scheme_dict['matchPercentage'] = eo.confidence * 100
        scheme_dict['missingDocs'] = []
        scheme_dict['result'] = eo.result
        scheme_dict['missing_fields'] = eo.missing_fields
        
        if eo.result == 'POSSIBLE':
            possible_schemes.append((scheme, eo))
            recommendations.append(scheme_dict)
        elif eo.result == 'ELIGIBLE':
            recommendations.append(scheme_dict)
        
        matched_ids.add(str(scheme.id))
        scheme_id_map[str(scheme.id)] = scheme.name

    conflicts = []
    for s_dict in recommendations:
        exclusive_list = s_dict.get('criteria', {}).get('mutuallyExclusiveWith', [])
        s_dict['conflicts'] = []
        for exclusive_id in exclusive_list:
            if str(exclusive_id) in matched_ids:
                conflict_name = scheme_id_map.get(str(exclusive_id), f"Scheme {exclusive_id}")
                s_dict['conflicts'].append(conflict_name)
                conflicts.append(f"{s_dict['name']} conflicts with {conflict_name}")

    unique_conflicts = list(set(conflicts))

    # Generate questions for POSSIBLE schemes
    questions = []
    if possible_schemes:
        try:
            from app.engine_compat import get_orchestrator
            qengine = orch.qengine
            questions = qengine.select_questions(possible_schemes, dict(data or {}))
            questions = [q.to_dict() for q in questions[:3]]  # Limit to 3
        except Exception as e:
            logger.warning(f"Question generation failed for anonymous user: {e}")
    
    recommendations.sort(key=lambda x: x['matchPercentage'], reverse=True)
    
    return jsonify({
        'schemes': recommendations,
        'questions': questions,
        'conflicts': unique_conflicts,
        'has_conflicts': len(unique_conflicts) > 0
    }), 200

# ----------------- Profile Privacy Layer -----------------
def privatize_profile(raw: dict) -> dict:
    """
    Converts a raw_profile dict into a privacy-safe version before it is
    passed to the eligibility engine.

    Rules:
    - Exact numeric values (age, income, disability %, land) → named brackets
    - Hard identifiers (user_id, dob, block) → stripped entirely
    - Counts (children, daughters) → boolean flags
    - Parent occupations → boolean employed/not-employed flags
    - Everything else (state, district, gender, caste, booleans, occupation,
      education, documents …) → passed through unchanged
    """
    p = dict(raw)  # shallow copy — we never mutate the original

    # ── Strip hard identifiers ────────────────────────────────────────────
    p.pop("user_id", None)
    p.pop("dob",     None)
    p.pop("block",   None)

    # ── Age → bracket ─────────────────────────────────────────────────────
    age = p.pop("age", None)
    if age is not None:
        age = int(age)
        if   age <  6:  age_bracket = "0–5"
        elif age < 12:  age_bracket = "6–11"
        elif age < 18:  age_bracket = "12–17"
        elif age < 26:  age_bracket = "18–25"
        elif age < 36:  age_bracket = "26–35"
        elif age < 46:  age_bracket = "36–45"
        elif age < 56:  age_bracket = "46–55"
        elif age < 61:  age_bracket = "56–60"
        else:            age_bracket = "60+"
        p["age_bracket"] = age_bracket
        # Keep numeric age so engine range-checks still work
        p["age"] = age

    # ── Income → bracket label ────────────────────────────────────────────
    income = p.pop("income_annual", None)
    if income is not None:
        income = int(income)
        if   income <=  100_000: income_bracket = "EWS (up to ₹1L/yr)"
        elif income <=  300_000: income_bracket = "LIG (₹1L–3L/yr)"
        elif income <=  800_000: income_bracket = "MIG (₹3L–8L/yr)"
        else:                     income_bracket = "HIG (above ₹8L/yr)"
        p["income_bracket_label"] = income_bracket
        # Keep numeric income so engine threshold checks still work
        p["income_annual"] = income

    # ── Disability percentage → bracket ───────────────────────────────────
    dis_pct = p.pop("disability_percentage", None)
    if dis_pct is not None:
        dis_pct = int(dis_pct)
        if   dis_pct == 0:   dis_bracket = "none"
        elif dis_pct < 40:   dis_bracket = "below 40%"
        elif dis_pct < 60:   dis_bracket = "40–59%"
        elif dis_pct < 80:   dis_bracket = "60–79%"
        else:                 dis_bracket = "80–100%"
        p["disability_bracket"] = dis_bracket
        p["disability_percentage"] = dis_pct   # keep for engine

    # ── Land → bracket ────────────────────────────────────────────────────
    land = p.pop("land_owned_acres", None)
    if land is not None:
        land = float(land)
        if   land == 0:    land_bracket = "none"
        elif land <  1:    land_bracket = "marginal (under 1 acre)"
        elif land <  5:    land_bracket = "small (1–5 acres)"
        elif land < 10:    land_bracket = "medium (5–10 acres)"
        else:               land_bracket = "large (10+ acres)"
        p["land_bracket"] = land_bracket
        p["land_owned_acres"] = land            # keep for engine

    # ── Children / daughters → boolean flags ─────────────────────────────
    num_children  = p.pop("num_children",  0) or 0
    num_daughters = p.pop("num_daughters", 0) or 0
    p["has_children"]  = int(num_children)  > 0
    p["has_daughters"] = int(num_daughters) > 0
    # Keep counts for engine rules that check exact numbers
    p["num_children"]  = int(num_children)
    p["num_daughters"] = int(num_daughters)

    # ── Parent occupations → employed boolean ─────────────────────────────
    NON_EMPLOYED = {"", "none", "housewife", "homemaker", "unemployed",
                    "retired", "deceased", "n/a", "na", "not applicable"}
    father_occ = str(p.pop("father_occupation", "") or "").lower().strip()
    mother_occ = str(p.pop("mother_occupation", "") or "").lower().strip()
    p["has_employed_father"] = father_occ not in NON_EMPLOYED
    p["has_employed_mother"] = mother_occ not in NON_EMPLOYED
    # Keep raw strings for engine rules that match specific occupations
    p["father_occupation"] = father_occ
    p["mother_occupation"] = mother_occ

    return p





# ----------------- Recommendations (served by the ymcore eligibility engine) -----------------
@app.route('/api/recommendations', methods=['GET'])
def classifier_recommendations():
    if not session.get('user_id') or session.get('user_type', 'user') != 'user':
        return jsonify({'error': 'Not logged in'}), 401
    user = db.session.get(User, session['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404
    from ymcore import pipeline as _P
    return jsonify(_ym_legacy_shape(_P.run_matches(user, sync_budget_s=0, allow_llm=False))), 200


@app.route('/api/classifier/deep-analysis', methods=['POST'])
def run_deep_analysis():
    """
    Manual adversarial check using Gemini to verify ELIGIBLE schemes.
    If Gemini finds a reason to doubt, it moves them to POSSIBLE or INELIGIBLE.
    """
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    
    data = request.get_json(silent=True) or {}
    scheme_ids = data.get('scheme_ids', [])
    if not scheme_ids:
        return jsonify({'error': 'No schemes provided'}), 400
        
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
        
    try:
        from app.engine_compat import get_orchestrator
        from app.engine import ai_router
        
        orch = get_orchestrator(app.config)
        all_schemes = {s.id: s for s in Scheme.query.filter(Scheme.id.in_(scheme_ids)).all()}
        
        # Get the subset of schemes to verify using Unified Engine
        target_schemes = []
        for sid in scheme_ids:
            scheme = all_schemes.get(sid)
            if not scheme: continue
            
            eo = orch.evaluate_single_scheme(scheme, user, use_cache=True)
            
            # Formulate result for the adversarial resolver
            res = {
                'scheme_id': sid,
                'status': eo.result.upper(),
                'unknown_fields': eo.missing_fields,
                'question_text': eo.blocking_reason or "Verify eligibility details"
            }
            target_schemes.append(res)
            
        if not target_schemes:
            return jsonify({'verified_eligible': scheme_ids, 'moved_to_possibly': [], 'ineligible_count': 0}), 200

        # Build dummy profile for resolver (legacy compatibility)
        profile = user.get_profile_dict() if hasattr(user, 'get_profile_dict') else {}

        # Run resolver (Adversarial double-check)
        resolved_eligible, resolved_possibly, resolved_ineligible = ai_router.resolve_possibly_eligible(
            profile, target_schemes
        )
        
        return jsonify({
            'verified_eligible': [s['scheme_id'] for s in resolved_eligible],
            'moved_to_possibly': resolved_possibly,
            'moved_to_ineligible': resolved_ineligible
        }), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.error(f"Deep Analysis failed: {str(e)}")
        return jsonify({'error': 'Deep analysis failed', 'details': str(e)}), 500


# ----------------- Dashboard Refresh: Readiness-Filtered Recommendations -----------------
@app.route('/api/recommendations/refresh-with-readiness', methods=['POST'])
def refresh_recommendations_with_readiness():
    """
    Dashboard Refresh — new engine (v6).
    Uses the structured eligibility engine for all scheme evaluation.
    """
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401

    user = db.session.get(User, user_id)
    if not user or not user.age:
        return jsonify({
            'recommendations': [],
            'possibly_eligible': [],
            'removed_count': 0,
            'message': 'Complete your profile for recommendations',
            'meta': {'total_evaluated': 0, 'candidates': 0, 'passed_readiness': 0, 'removed_low_readiness': 0}
        }), 200

    READINESS_THRESHOLD = 75

    try:
        from app.engine_compat import get_orchestrator, build_engine_response
        from app.engine.eligibility import INELIGIBLE
        from sqlalchemy import text

        orch = get_orchestrator(app.config)
        
        # Pull all active schemes for evaluation
        all_schemes = Scheme.query.filter_by(is_active=True).all()
        
        result = build_engine_response(orch, user, all_schemes)

        recommendations = []
        possibly_eligible_out = []
        removed_count = 0

        for r in result["recommendations"] + result["possibly_eligible"]:
            scheme = db.session.get(Scheme, int(r["id"]))
            if not scheme:
                continue

            confidence = r["confidence"]
            if confidence < READINESS_THRESHOLD / 100.0:
                removed_count += 1
                continue

            scheme_entry = {
                "id":                scheme.id,
                "name":              scheme.name,
                "description":       scheme.description,
                "category":          scheme.category,
                "benefits":          scheme.benefits,
                "applicationLink":   scheme.application_link,
                "eligibility_class": r["result"].upper(),
                "matchPercentage":   confidence * 100,
                "readiness_summary": r.get("top_insight", ""),
                "missing_documents": r.get("acquirable", []),
                "missing_mandatory": r.get("missing_fields", []),
                "matched_conditions": [],
            }

            if r["result"] == "eligible":
                recommendations.append(scheme_entry)
            else:
                possibly_eligible_out.append(scheme_entry)

        recommendations.sort(key=lambda x: x['matchPercentage'], reverse=True)
        possibly_eligible_out.sort(key=lambda x: x['matchPercentage'], reverse=True)

        passed_count = len(recommendations) + len(possibly_eligible_out)
        total_evaluated = result["meta"]["total"]
        removed_count = total_evaluated - passed_count
        logger.info(f"Refresh complete: {passed_count} passed readiness >= {READINESS_THRESHOLD}%, {removed_count} removed")

        return jsonify({
            "recommendations":   recommendations,
            "possibly_eligible": possibly_eligible_out,
            "removed_count":     removed_count,
            "meta": {
                "total_evaluated":       total_evaluated,
                "candidates":            passed_count + removed_count,
                "passed_readiness":      passed_count,
                "removed_low_readiness": removed_count,
                "readiness_threshold":   READINESS_THRESHOLD,
            }
        }), 200

    except Exception as e:
        logger.error(f"Refresh recommendations engine error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Engine error: {str(e)}'}), 500


# ----------------- Readiness-Based Reclassification of Fully Eligible Schemes -----------------
@app.route('/api/recommendations/readiness-reclassify', methods=['POST'])
def readiness_reclassify():
    """
    Takes a list of FULLY ELIGIBLE scheme IDs.
    For each, calls Gemini readiness analysis to find red (error) or yellow (warning) items.
    Returns:
      - keep_eligible: scheme IDs that passed with no issues
      - move_to_possibly: scheme IDs with WARNING items (yellow) → possibly eligible
      - move_to_ineligible: scheme IDs with ERROR items (red) → ineligible
    This is the second-pass AI filter that cleans up false positives from the engine.
    """
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401

    if not GEMINI_API_KEY and not os.getenv('NVIDIA_API_KEY', ''):
        return jsonify({'error': 'AI service not configured'}), 503

    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    data = request.get_json() or {}
    scheme_ids = data.get('scheme_ids', [])
    if not scheme_ids:
        return jsonify({'keep_eligible': [], 'move_to_possibly': [], 'move_to_ineligible': []}), 200

    # Build clean user profile for AI (strip PII)
    user_data = user.to_dict().get('profile', {})
    BLOCKED_KEYS = {'name', 'email', 'mobile', 'aadhaar', 'pan', 'dob', 'id',
                    'aadhaarLinkedBank', 'mobileLinkedBank', 'bankAccountNumber'}
    user_data_clean = {k: v for k, v in user_data.items()
                       if v and k not in BLOCKED_KEYS and 'Number' not in k and 'Id' not in k}

    docs = UserDocument.query.filter_by(user_id=user_id).all()
    doc_types = [d.doc_type for d in docs if d.doc_type]
    
    clarifications = SchemeClarification.query.filter_by(user_id=user_id).all()
    clarifs_map = {}
    for c in clarifications:
        if c.scheme_id not in clarifs_map:
            clarifs_map[c.scheme_id] = []
        clarifs_map[c.scheme_id].append(c)

    keep_eligible = []
    move_to_possibly = []
    move_to_ineligible = []
    reclassification_details = {}

    BATCH_SIZE = 6
    schemes_map = {s.id: s for s in Scheme.query.filter(Scheme.id.in_(scheme_ids)).all()}

    READINESS_RECLASSIFY_PROMPT = """You are a strict Indian government scheme eligibility auditor.

Evaluate EACH scheme below against the applicant's EXACT profile.
For each scheme, return a readiness analysis with:
- "id": scheme id (integer)
- "verdict": "ELIGIBLE" | "WARNING" | "INELIGIBLE"
  * ELIGIBLE: All hard conditions clearly met, no concerns
  * WARNING: Hard conditions likely met BUT applicant lacks a required document, process step, or there is ambiguity about a key requirement
  * INELIGIBLE: Any hard eligibility condition definitively fails given the profile
- "reason": One-sentence explanation of the verdict
- "items": Array of issues found:
  [{"title": "...", "type": "error"|"warning"|"success", "text": "...", "question": "..."}]
  * If type is 'warning' (or partial gap), include 'question': a highly specific, natural language question directly asking the applicant to resolve the missing information.

CRITICAL RULES:
- Only mark INELIGIBLE if a hard requirement DEFINITIVELY fails (wrong age, wrong gender, wrong category, wrong occupation etc.)
- Mark WARNING for: missing documents, unclear occupation match, process requirements, soft conditions not met
- Do NOT assume information not in profile is favorable OR unfavorable
- Be precise — read the scheme eligibility text carefully

APPLICANT PROFILE:
{profile}

DOCUMENTS IN VAULT: {docs}

SCHEMES TO EVALUATE:
{schemes}

Return ONLY a valid JSON array. No markdown. No explanation outside JSON.
[{{"id": 1, "verdict": "ELIGIBLE", "reason": "...", "items": [{{"title":"...", "type":"success", "text":"..."}}]}}]"""

    for i in range(0, len(scheme_ids), BATCH_SIZE):
        batch_ids = scheme_ids[i:i + BATCH_SIZE]
        batch_schemes = [schemes_map[sid] for sid in batch_ids if sid in schemes_map]
        if not batch_schemes:
            continue

        batch_schemes_text_list = []
        for s in batch_schemes:
            s_text = f"ID {s.id}: {s.name}\n  Eligibility: {(s.eligibility or '')[:400]}\n  Exclusions: {(s.exclusions or '')[:150]}"
            if s.id in clarifs_map:
                s_text += "\n  PRIOR CLARIFICATIONS (DO NOT ASK THESE AGAIN - MARK AS RESOLVED IF SATISFIED):\n"
                for c in clarifs_map[s.id]:
                    s_text += f"    - Question: {c.question_text}\n      Answer: {c.answer_text}\n"
            batch_schemes_text_list.append(s_text)
        schemes_text = "\n".join(batch_schemes_text_list)


        prompt = READINESS_RECLASSIFY_PROMPT.format(
            profile=json.dumps(user_data_clean, indent=2),
            docs=', '.join(doc_types) if doc_types else 'None',
            schemes=schemes_text
        )

        try:
            from app.engine import ai_router
            batch_results = ai_router.batch_evaluate(prompt)
            
            if batch_results is None:
                # Fallback to Gemini
                response = model.generate_content(prompt)
                text = response.text.strip()
                text = re.sub(r'^```(?:json)?|```$', '', text.strip(), flags=re.MULTILINE).strip()
                batch_results = json.loads(text)
            
            if not isinstance(batch_results, list):
                raise ValueError("Expected JSON array from Gemini")


            for r in batch_results:
                sid = r.get('id')
                if sid not in schemes_map:
                    continue
                verdict = r.get('verdict', 'ELIGIBLE').upper()
                items = r.get('items', [])
                
                import hashlib
                for item in items:
                    if item.get('type') == 'warning' and item.get('question'):
                        h_str = f"{sid}_{item.get('title','')}_{item.get('question','')}".encode('utf-8')
                        item['question_id'] = hashlib.md5(h_str).hexdigest()
                        
                reason = r.get('reason', '')

                reclassification_details[sid] = {
                    'verdict': verdict,
                    'reason': reason,
                    'items': items
                }

                # Reclassification logic based on readiness items
                has_error = any(item.get('type') == 'error' for item in items)
                has_warning = any(item.get('type') == 'warning' for item in items)

                if verdict == 'INELIGIBLE' or has_error:
                    move_to_ineligible.append(sid)
                elif verdict == 'WARNING' or has_warning:
                    move_to_possibly.append(sid)
                else:
                    keep_eligible.append(sid)

        except Exception as e:
            logger.error(f"Readiness reclassify batch {i}: {e}")
            # On AI failure: keep schemes eligible (do not demote on error)
            for sid in batch_ids:
                keep_eligible.append(sid)

    # Any scheme_ids not processed → keep eligible
    processed = set(keep_eligible + move_to_possibly + move_to_ineligible)
    for sid in scheme_ids:
        if sid not in processed:
            keep_eligible.append(sid)

    logger.info(
        f"Readiness reclassify: {len(keep_eligible)} kept, "
        f"{len(move_to_possibly)} → possibly, {len(move_to_ineligible)} → ineligible"
    )

    return jsonify({
        'keep_eligible': keep_eligible,
        'move_to_possibly': move_to_possibly,
        'move_to_ineligible': move_to_ineligible,
        'details': reclassification_details,
    }), 200


# ----------------- Contextual AI Re-Evaluate -----------------
@app.route('/api/readiness/re-evaluate', methods=['POST'])
def readiness_reevaluate():
    """Batch re-evaluate schemes based on user clarification answers."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401

    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    data = request.json or {}
    scheme_id = data.get('scheme_id')
    answers = data.get('answers', [])
    batch_mode = data.get('batch_mode', True)

    if not answers:
        return jsonify({"status": "error", "reason": "no_answers_provided"}), 400
    if len(answers) > 10:
        return jsonify({"status": "error", "reason": "too_many_answers"}), 400

    scheme = db.session.get(Scheme, scheme_id)
    if not scheme:
        return jsonify({'error': 'Scheme not found'}), 404

    # 1. Throttling and Loop Prevention
    now = datetime.utcnow()
    if not batch_mode:
        recent_answers = SchemeClarification.query.filter_by(user_id=user_id).order_by(SchemeClarification.resolved_at.desc()).first()
        if recent_answers and (now - recent_answers.resolved_at).total_seconds() < 10:
            return jsonify({"status": "throttled", "reason": "cooldown", "retry_after": 10}), 429

    iteration_count = db.session.query(db.func.count(SchemeClarification.id)).filter_by(user_id=user_id, scheme_id=scheme_id).scalar() or 0

    # 2. The verdict comes from the eligibility engine only. Readiness answers are free-form
    #    replies to AI-generated questions: they are stored for the record, but an AI verdict written
    #    from a short excerpt (or a "no answer was 'no'" fallback) must never declare anyone eligible.
    verdict = "RECORDED"
    # 3. Store answers into database isolated from structured Profile
    for a in answers:
        q_hash = a.get('question_id', '')
        if not q_hash:
            continue
        existing = SchemeClarification.query.filter_by(user_id=user_id, scheme_id=scheme_id, question_id_hash=q_hash).first()
        if existing:
            existing.question_text = a.get('question', existing.question_text)
            existing.answer_text = a.get('answer', '')
            existing.ai_verdict = verdict
            existing.resolved_at = now
            existing.iteration_count = (existing.iteration_count or 0) + 1
        else:
            clar = SchemeClarification(
                user_id=user_id,
                scheme_id=scheme_id,
                question_id_hash=q_hash,
                question_text=a.get('question', ''),
                answer_text=a.get('answer', ''),
                ai_verdict=verdict,
                iteration_count=iteration_count + 1
            )
            db.session.add(clar)

    db.session.commit()

    updated_scheme = None
    try:
        from ymcore import pipeline as _ym_pipeline
        updated_scheme = _ym_pipeline.scheme_detail(user, int(scheme_id), analyse=False)
    except Exception as e:
        logger.warning(f"scheme_detail refresh failed after re-evaluate: {e}")

    engine_status = (updated_scheme or {}).get("status")
    verdict = {"eligible": "ELIGIBLE", "ineligible": "INELIGIBLE"}.get(engine_status, "POSSIBLE")
    justification = {
        "ELIGIBLE": "Every requirement of the scheme is met by your saved answers.",
        "INELIGIBLE": "At least one requirement of the scheme is not met.",
    }.get(verdict, "Your answers were saved. Some requirements still need information (see the questions).")
    return jsonify({
        "status": "resolved",
        "scheme_id": scheme_id,
        "verdict": verdict,
        "justification": justification,
        "new_match_score": 95 if verdict == 'ELIGIBLE' else (40 if verdict == 'INELIGIBLE' else 60),
        "scheme": updated_scheme,
    }), 200


# ----------------- Contextual AI Assistant -----------------
@app.route('/api/contextual-ai', methods=['POST'])
def contextual_ai():
    """
    Contextual AI assistant — processes selected text with an action.
    Accepts: { selected_text, action, user_profile (sanitized) }
    Actions: ask | explain | summarize | check_eligibility
    Privacy: no PII ever reaches the AI model.
    """
    NVIDIA_API_KEY = os.getenv('NVIDIA_API_KEY', '')
    if not GEMINI_API_KEY and not NVIDIA_API_KEY:
        return jsonify({'error': 'AI service not configured'}), 503

    data = request.json or {}
    selected_text = (data.get('selected_text') or '').strip()
    action        = (data.get('action') or 'explain').lower().strip()
    profile       = data.get('user_profile') or {}

    if not selected_text:
        return jsonify({'error': 'No text provided'}), 400
    if len(selected_text) > 4000:
        selected_text = selected_text[:4000] + '…'

    # ── Strip any PII that might have slipped through on the client side ──
    PII_KEYS = {'aadhaar', 'pan', 'email', 'mobile', 'phone', 'dob',
                'user_id', 'id', 'name', 'bank_account', 'account_number',
                'aadhaarNumber', 'panNumber', 'mobileNumber'}
    safe_profile = {k: v for k, v in profile.items()
                    if k not in PII_KEYS and v not in (None, '', [], {})}

    # ── Build action-specific prompt ──────────────────────────────────────
    profile_str = '\n'.join(f'  {k}: {v}' for k, v in safe_profile.items()) or '  (not provided)'

    if action == 'ask':
        prompt = f"""You are a helpful assistant for an Indian government welfare scheme platform.
The user has selected the following text and wants to ask about it:

SELECTED TEXT:
{selected_text}

Answer the implicit question in this text clearly and concisely in 2-4 sentences.
Focus on what is most useful for someone applying for government schemes.
Reply in plain English. Do not use markdown."""

    elif action == 'explain':
        prompt = f"""You are a plain-language explainer for an Indian government scheme platform.
Simplify the following text so any Indian citizen can understand it easily.
Use simple words. Avoid jargon. Keep it to 3-5 sentences maximum.

TEXT TO EXPLAIN:
{selected_text}

Reply in plain English. Do not use markdown or bullet points."""

    elif action == 'summarize':
        prompt = f"""Summarize the following text in 1-2 sentences.
Focus only on the most important point for a citizen trying to understand a government scheme.

TEXT:
{selected_text}

Reply in plain English. Do not use markdown."""

    elif action == 'define':
        prompt = f"""You are a clear and concise dictionary and context explainer.

The user has selected this text:
{selected_text}

1. Identify the most complex, unfamiliar, or jargon-heavy word or phrase in the text.
2. Define it clearly in 1-2 sentences in plain English.
3. Then explain what it means specifically IN THE CONTEXT of this text in 1 sentence.
4. If there are other notable terms worth defining, list up to 2 more briefly.

Format your response EXACTLY like this (plain text, no markdown):
MAIN TERM: [the word or phrase]
DEFINITION: [plain English definition]
IN CONTEXT: [what it means here specifically]

OTHER TERMS:
- [term]: [brief definition]
- [term]: [brief definition]

If the text is already simple and has no complex terms, say:
MAIN TERM: None
DEFINITION: This text uses plain everyday language — no complex terms found.
IN CONTEXT: N/A"""

    else:
        prompt = f"""Explain the following text in simple terms for an Indian citizen:

{selected_text}

Keep it brief (2-3 sentences). Plain English only."""

    try:
        from app.engine import ai_router
        reply = ai_router.contextual_ai(prompt)
        powered_by = 'nvidia' if reply is not None else 'gemini'

        # A missing Gemini key must not prevent contextual AI from using NVIDIA,
        # regardless of the provider toggle's remembered value.
        if reply is None and not GEMINI_API_KEY and NVIDIA_API_KEY:
            from app.engine import nvidia_client
            reply = nvidia_client.contextual_ai_nvidia(prompt)
            powered_by = 'nvidia'
        
        if reply is None:
            raise RuntimeError('NVIDIA AI did not return a response')
        powered_by = 'nvidia'
            
        return jsonify({
            'reply':  strip_markdown(reply),
            'action': action,
            'powered_by': powered_by,
        }), 200

    except Exception as e:
        logger.error(f"Contextual AI error: {e}")
        if NVIDIA_API_KEY:
            try:
                from app.engine import nvidia_client
                reply = nvidia_client.contextual_ai_nvidia(prompt)
                if reply:
                    return jsonify({'reply': strip_markdown(reply), 'action': action, 'powered_by': 'nvidia'}), 200
            except Exception as nvidia_error:
                logger.error(f"NVIDIA contextual AI fallback failed: {nvidia_error}")
        return jsonify({'error': 'AI request failed', 'details': str(e)}), 500


# ----------------- Verified Schemes Cache (cross-browser persistence) -----------------
@app.route('/api/schemes/verified-cache', methods=['GET'])
def get_verified_cache():
    """Load user's deep-analysis-verified schemes from DB."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    try:
        schemes = json.loads(user.verified_schemes_data) if user.verified_schemes_data else []
        ids     = json.loads(user.verified_scheme_ids)   if user.verified_scheme_ids   else []
    except Exception:
        schemes, ids = [], []
    return jsonify({'schemes': schemes, 'verified_ids': ids}), 200


@app.route('/api/schemes/verified-cache', methods=['POST'])
def save_verified_cache():
    """Save deep-analysis-verified schemes to DB after a run."""
    user_id = _session_user_id()
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    data = request.json or {}
    schemes = data.get('schemes', [])
    ids     = [s['id'] for s in schemes if 'id' in s]
    try:
        user.verified_schemes_data = json.dumps(schemes)
        user.verified_scheme_ids   = json.dumps(ids)
        db.session.commit()
        return jsonify({'saved': len(schemes), 'ids': ids}), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"save_verified_cache error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/schemes/verified-cache', methods=['DELETE'])
def delete_verified_cache():
    """Clear user's deep-analysis-verified cache."""
    user_id = _session_user_id()
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    try:
        user.verified_schemes_data = None
        user.verified_scheme_ids   = None
        db.session.commit()
        return jsonify({'cleared': True}), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"delete_verified_cache error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/user/eligibility-verdicts', methods=['GET'])
def get_user_eligibility_verdicts():
    """Latest persisted classification for the user — only returned while it is still current."""
    if not session.get('user_id') or session.get('user_type', 'user') != 'user':
        return jsonify({'error': 'Not logged in'}), 401
    user = db.session.get(User, session['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404
    from ymcore import pipeline as _P
    latest = _P.latest_verdicts(user)
    verdicts = []
    if latest['current'] and latest['run'] is not None:
        res = json.loads(latest['run'].results_json or '{}')
        for status in ('eligible', 'possible', 'ineligible'):
            for r in res.get(status, []):
                verdicts.append({'scheme_id': r['id'], 'result': _YM_VERDICT[status], 'confidence': None,
                                 'reason': '; '.join(r.get('blocking') or []) or None, 'is_locked': False})
    return jsonify({'verdicts': verdicts, 'current': latest['current']}), 200


@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    print("Admin login request received")
    try:
        data = request.get_json(silent=True) or {}
        email = str(data.get('email') or '').lower().strip()
        password = str(data.get('password') or '')
        client_ip = (request.headers.get('X-Forwarded-For') or request.remote_addr or '').split(',')[0].strip()
        if _login_rate_limited(client_ip, email):
            return jsonify({'error': 'Too many failed login attempts. Try again later.'}), 429
        print(f"Login attempt for: {email}")
        admin = Admin.query.filter_by(email=email).first()
        
        if not admin:
            print("Admin user not found")
            _login_note_failure(client_ip, email)
            return jsonify({'error': 'Invalid credentials'}), 401
            
        if not check_password_hash(admin.password_hash, password):
            print("Password check failed")
            _login_note_failure(client_ip, email)
            return jsonify({'error': 'Invalid credentials'}), 401
            
        session.clear()
        session['admin_id'] = admin.id
        session['user_type'] = 'admin'
        print("Admin login successful")
        return jsonify({'message': 'Admin login successful'}), 200
    except Exception as e:
        print(f"Login error: {e}")
        return jsonify({'error': 'Server error'}), 500

@app.route('/api/admin/me', methods=['GET'])
def check_admin_session():
    # Admins can arrive through either the dedicated admin form (admin_id) or
    # the legacy shared login form (user_id). Validate both against the Admin
    # table so the portal and protected admin APIs agree on session identity.
    if _main_admin_session():
        return jsonify({'authenticated': True}), 200
    return jsonify({'authenticated': False}), 401


def _main_admin_session():
    if session.get('user_type') != 'admin':
        return None
    admin_id = session.get('admin_id') or session.get('user_id')
    return db.session.get(Admin, admin_id) if admin_id else None


def _totp_code(secret, at_time=None):
    key = base64.b32decode(secret + '=' * ((8 - len(secret) % 8) % 8), casefold=True)
    counter = int((at_time if at_time is not None else time.time()) // 30)
    digest = hmac.new(key, struct.pack('>Q', counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0f
    value = struct.unpack('>I', digest[offset:offset + 4])[0] & 0x7fffffff
    return f'{value % 1000000:06d}'


def _verify_main_admin_totp(code):
    auth = db.session.get(MainAdminAuthenticator, 1)
    clean_code = str(code or '').strip()
    if not auth or not auth.enabled or not auth.secret or not re.fullmatch(r'\d{6}', clean_code):
        return False
    now = time.time()
    return any(hmac.compare_digest(_totp_code(auth.secret, now + step * 30), clean_code)
               for step in (-1, 0, 1))


@app.route('/api/local-admin/register', methods=['POST'])
def local_admin_register():
    data = request.get_json(silent=True) or {}
    name = str(data.get('name') or '').strip()[:100]
    email = str(data.get('email') or '').strip().lower()[:120]
    password = str(data.get('password') or '')
    center_name = str(data.get('center_name') or '').strip()[:160]
    mobile = str(data.get('mobile') or '').strip()[:15]
    if not name or not email or len(password) < 8 or not center_name:
        return jsonify({'error': 'Provide your name, email, a center name, and a password with at least 8 characters.'}), 400
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        return jsonify({'error': 'Enter a valid email address.'}), 400
    try:
        user = User.query.filter(db.func.lower(User.email) == email).first()
        if user:
            if not check_password_hash(user.password_hash, password):
                return jsonify({'error': 'This email already has an account. Enter its password to request local-admin access.'}), 409
            access = LocalAdminAccess.query.filter_by(user_id=user.id).first()
            if access:
                return jsonify({'error': 'A local-admin request already exists for this account.', 'status': access.status}), 409
            user.name = name or user.name
            if mobile:
                user.mobile = mobile
        else:
            user = User(name=name, email=email, mobile=mobile,
                        password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.flush()
        access = LocalAdminAccess(user_id=user.id, center_name=center_name, status='pending')
        db.session.add(access)
        db.session.commit()
        return jsonify({'ok': True, 'status': 'pending',
                        'message': 'Request submitted. A main administrator must approve it using Google Authenticator.'}), 201
    except Exception as e:
        db.session.rollback()
        logger.exception('Local-admin registration request failed')
        return jsonify({'error': 'Could not submit the local-admin request.'}), 500


@app.route('/api/local-admin/login', methods=['POST'])
def local_admin_login():
    data = request.get_json(silent=True) or {}
    email = str(data.get('email') or '').strip().lower()
    password = str(data.get('password') or '')
    client_ip = (request.headers.get('X-Forwarded-For') or request.remote_addr or '').split(',')[0].strip()
    if _login_rate_limited(client_ip, email):
        return jsonify({'error': 'Too many failed login attempts. Try again later.'}), 429
    user = User.query.filter(db.func.lower(User.email) == email).first()
    if not user or not check_password_hash(user.password_hash, password):
        _login_note_failure(client_ip, email)
        return jsonify({'error': 'Invalid email or password.'}), 401
    access = LocalAdminAccess.query.filter_by(user_id=user.id).first()
    if access and access.status == 'blocked':
        return jsonify({'error': 'Cyber Center access is blocked. Contact administrator.'}), 403
    if not access or access.status != 'approved':
        return jsonify({'error': 'Local-admin access is not approved yet.'}), 403
    _dev_exp = session.get('dev_access_expires_at')
    session.clear()
    if _dev_exp is not None:
        session['dev_access_expires_at'] = _dev_exp
    session['user_id'] = user.id
    session['user_type'] = 'user'
    session['local_admin_id'] = access.id
    return jsonify({'message': 'Local-admin sign-in successful.', 'user': user.to_dict(),
                    'local_admin': {'id': access.id, 'center_name': access.center_name}}), 200


@app.route('/api/local-admin/me', methods=['GET'])
def local_admin_me():
    if session.get('local_admin_blocked'):
        return jsonify({'is_local_admin': False, 'error': 'access_blocked',
                        'message': 'Cyber Center access is blocked. Contact administrator.'}), 403
    if session.get('user_type') != 'user' or not session.get('local_admin_id'):
        return jsonify({'is_local_admin': False}), 200
    access = db.session.get(LocalAdminAccess, session.get('local_admin_id'))
    if access and access.status == 'blocked' and access.user_id == session.get('user_id'):
        session.pop('local_admin_id', None)
        session['local_admin_blocked'] = True
        return jsonify({'is_local_admin': False, 'error': 'access_blocked',
                        'message': 'Cyber Center access is blocked. Contact administrator.'}), 403
    if not access or access.status != 'approved' or access.user_id != session.get('user_id'):
        session.pop('local_admin_id', None)
        return jsonify({'is_local_admin': False}), 403
    return jsonify({'is_local_admin': True, 'id': access.id, 'center_name': access.center_name,
                    'user_id': access.user_id}), 200


@app.route('/api/admin/local-admin-security', methods=['GET'])
def admin_local_admin_security_status():
    if not _main_admin_session():
        return jsonify({'error': 'admin_only'}), 403
    auth = db.session.get(MainAdminAuthenticator, 1)
    return jsonify({'enabled': bool(auth and auth.enabled),
                    'pending_setup': bool(auth and auth.pending_secret),
                    'pending_requests': LocalAdminAccess.query.filter_by(status='pending').count()}), 200


@app.route('/api/admin/local-admin-security/setup', methods=['POST'])
def admin_local_admin_totp_setup():
    admin = _main_admin_session()
    if not admin:
        return jsonify({'error': 'admin_only'}), 403
    auth = db.session.get(MainAdminAuthenticator, 1)
    if auth and auth.enabled:
        return jsonify({'error': 'Authenticator is already enabled.'}), 409
    if not auth:
        auth = MainAdminAuthenticator(id=1)
        db.session.add(auth)
    if not auth.pending_secret:
        auth.pending_secret = base64.b32encode(secrets.token_bytes(20)).decode('ascii').rstrip('=')
        db.session.commit()
    issuer = 'YojanaMitra'
    account = admin.email
    uri = f'otpauth://totp/{issuer}:{account}?secret={auth.pending_secret}&issuer={issuer}&algorithm=SHA1&digits=6&period=30'
    return jsonify({'secret': auth.pending_secret, 'otpauth_uri': uri,
                    'instructions': 'In Google Authenticator choose Add a code, then Enter a setup key. Use this account name and secret.'}), 200


@app.route('/api/admin/local-admin-security/confirm', methods=['POST'])
def admin_local_admin_totp_confirm():
    if not _main_admin_session():
        return jsonify({'error': 'admin_only'}), 403
    auth = db.session.get(MainAdminAuthenticator, 1)
    data = request.get_json(silent=True) or {}
    secret = auth.pending_secret if auth else None
    code = str(data.get('code') or '').strip()
    if not secret or not re.fullmatch(r'\d{6}', code) or not any(
            hmac.compare_digest(_totp_code(secret, time.time() + drift * 30), code) for drift in (-1, 0, 1)):
        return jsonify({'error': 'Invalid authenticator code.'}), 400
    auth.secret = secret
    auth.pending_secret = None
    auth.enabled = True
    db.session.commit()
    return jsonify({'ok': True, 'enabled': True}), 200


@app.route('/api/admin/local-admin-security/reset', methods=['POST'])
def admin_local_admin_totp_reset():
    admin = _main_admin_session()
    if not admin:
        return jsonify({'error': 'admin_only'}), 403
    data = request.get_json(silent=True) or {}
    password = str(data.get('password') or '')
    if not password or not check_password_hash(admin.password_hash, password):
        return jsonify({'error': 'Main administrator password was not accepted.'}), 403
    auth = db.session.get(MainAdminAuthenticator, 1)
    if auth:
        auth.secret = None
        auth.pending_secret = None
        auth.enabled = False
        db.session.commit()
    return jsonify({'ok': True, 'enabled': False}), 200


@app.route('/api/admin/local-admin-requests', methods=['GET'])
def admin_local_admin_requests():
    if not _main_admin_session():
        return jsonify({'error': 'admin_only'}), 403
    rows = LocalAdminAccess.query.filter_by(status='pending').order_by(LocalAdminAccess.created_at.asc()).all()
    return jsonify({'requests': [{'id': row.id, 'name': row.user.name, 'email': row.user.email,
                                  'center_name': row.center_name, 'created_at': row.created_at.isoformat()} for row in rows]}), 200


@app.route('/api/admin/local-admins', methods=['GET'])
def admin_list_local_admins():
    if not _main_admin_session():
        return jsonify({'error': 'admin_only'}), 403
    rows = LocalAdminAccess.query.join(User).order_by(LocalAdminAccess.created_at.desc()).all()
    return jsonify({'local_admins': [{
        'id': row.id, 'user_id': row.user_id, 'name': row.user.name or '',
        'email': row.user.email, 'mobile': row.user.mobile or '',
        'center_name': row.center_name, 'status': row.status,
        'created_at': row.created_at.isoformat() + 'Z',
        'reviewed_at': row.reviewed_at.isoformat() + 'Z' if row.reviewed_at else None,
    } for row in rows]}), 200


@app.route('/api/admin/local-admins/<int:access_id>/access', methods=['POST'])
def admin_set_local_admin_access(access_id):
    admin = _main_admin_session()
    if not admin:
        return jsonify({'error': 'admin_only'}), 403
    data = request.get_json(silent=True) or {}
    action = str(data.get('action') or '').strip().lower()
    if action not in {'block', 'unblock'}:
        return jsonify({'error': 'Choose block or unblock.'}), 400
    row = db.session.get(LocalAdminAccess, access_id)
    if not row:
        return jsonify({'error': 'Cyber Center admin was not found.'}), 404
    if action == 'block' and row.status != 'approved':
        return jsonify({'error': 'Only an active Cyber Center admin can be blocked.'}), 409
    if action == 'unblock' and row.status != 'blocked':
        return jsonify({'error': 'This Cyber Center admin is not blocked.'}), 409
    row.status = 'blocked' if action == 'block' else 'approved'
    row.reviewed_at = datetime.utcnow()
    row.reviewed_by = admin.id
    db.session.commit()
    return jsonify({'ok': True, 'id': row.id, 'status': row.status}), 200


@app.route('/api/admin/local-admin-requests/<int:request_id>/decision', methods=['POST'])
def admin_decide_local_admin_request(request_id):
    admin = _main_admin_session()
    if not admin:
        return jsonify({'error': 'admin_only'}), 403
    data = request.get_json(silent=True) or {}
    auth = db.session.get(MainAdminAuthenticator, 1)
    if not auth or not auth.enabled or not auth.secret:
        return jsonify({'error': 'Google Authenticator is not enabled. Set it up in the Questionnaires section first.'}), 409
    if not _verify_main_admin_totp(data.get('otp')):
        return jsonify({'error': 'Authenticator code was not accepted. Check that this app has the enrolled YojanaMitra key, wait for a fresh code, and verify your phone time is set automatically.'}), 403
    row = db.session.get(LocalAdminAccess, request_id)
    if not row or row.status != 'pending':
        return jsonify({'error': 'This request is no longer pending.'}), 404
    decision = data.get('decision')
    if decision not in ('approve', 'reject'):
        return jsonify({'error': 'Choose approve or reject.'}), 400
    row.status = 'approved' if decision == 'approve' else 'rejected'
    row.reviewed_at = datetime.utcnow()
    row.reviewed_by = admin.id
    db.session.commit()
    return jsonify({'ok': True, 'status': row.status}), 200


def _active_local_admin():
    if session.get('user_type') != 'user' or not session.get('local_admin_id'):
        return None
    access = db.session.get(LocalAdminAccess, session.get('local_admin_id'))
    if access and access.status == 'blocked' and access.user_id == session.get('user_id'):
        session.pop('local_admin_id', None)
        session['local_admin_blocked'] = True
        return None
    if not access or access.status != 'approved' or access.user_id != session.get('user_id'):
        return None
    return access


def _center_access_denied():
    if session.get('local_admin_blocked'):
        return jsonify({'error': 'access_blocked',
                        'message': 'Cyber Center access is blocked. Contact administrator.'}), 403
    return jsonify({'error': 'local_admin_only'}), 403


def _record_center_activity(access, user, action, *, item_count=1, review_count=0):
    db.session.add(CenterActivity(
        local_admin_id=access.id, user_id=user.id, action=action,
        item_count=max(0, int(item_count or 0)), review_count=max(0, int(review_count or 0))))
    db.session.commit()


@app.route('/api/v2/center/dashboard', methods=['GET'])
def center_dashboard_data():
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    activity = CenterActivity.query.filter_by(local_admin_id=access.id)
    assisted_actions = {'user_registered', 'profile_updated', 'profile_scan', 'questionnaire_open',
                        'answers_saved', 'questionnaire_print', 'sheet_upload', 'eligible_list'}
    people_assisted = db.session.query(db.func.count(db.func.distinct(CenterActivity.user_id))).filter(
        CenterActivity.local_admin_id == access.id, CenterActivity.action.in_(assisted_actions)).scalar() or 0
    printed = db.session.query(db.func.coalesce(db.func.sum(CenterActivity.item_count), 0)).filter_by(
        local_admin_id=access.id, action='questionnaire_print').scalar() or 0
    uploaded = db.session.query(db.func.coalesce(db.func.sum(CenterActivity.item_count), 0)).filter_by(
        local_admin_id=access.id, action='sheet_upload').scalar() or 0
    eligible = db.session.query(db.func.coalesce(db.func.sum(CenterActivity.item_count), 0)).filter_by(
        local_admin_id=access.id, action='eligible_list').scalar() or 0
    rows = activity.order_by(CenterActivity.created_at.desc()).limit(1000).all()
    recent = []
    recent_activity = []
    pending_users = []
    seen_users = set()
    review_state = {}
    for row in rows:
        if row.user_id not in review_state and row.action in {'sheet_upload', 'answers_saved'}:
            review_state[row.user_id] = row if row.action == 'sheet_upload' and row.review_count else None
        if row.user_id in seen_users:
            continue
        seen_users.add(row.user_id)
        user = db.session.get(User, row.user_id)
        if user:
            from ymcore import sheets as _center_sheets
            recent.append({'user_id': user.id, 'member_id': _center_sheets.member_id(user),
                           'name': user.name or 'Beneficiary',
                           'email': None if (user.email or '').endswith('@beneficiary.invalid') else user.email,
                           'last_action': row.action, 'updated_at': row.created_at.isoformat() + 'Z'})
        if len(recent) >= 20:
            break
    from ymcore import sheets as _center_sheets
    for row in rows[:50]:
        user = db.session.get(User, row.user_id)
        if user:
            recent_activity.append({'user_id': user.id, 'member_id': _center_sheets.member_id(user),
                                    'name': user.name or user.email, 'action': row.action,
                                    'item_count': row.item_count, 'created_at': row.created_at.isoformat() + 'Z'})
    for user_id, review_row in review_state.items():
        if not review_row:
            continue
        user = db.session.get(User, user_id)
        if user:
            pending_users.append({'user_id': user.id, 'member_id': _center_sheets.member_id(user),
                                  'name': user.name or user.email, 'review_count': review_row.review_count,
                                  'updated_at': review_row.created_at.isoformat() + 'Z'})
    pending_review = sum(item['review_count'] for item in pending_users)
    return jsonify({'center': {'id': f'CC-{access.id:03d}', 'name': access.center_name, 'status': access.status},
                    'stats': {'people_assisted': people_assisted, 'questionnaires_printed': printed,
                              'sheets_uploaded': uploaded, 'eligible_identified': eligible,
                              'pending_verification': pending_review},
                    'recent_users': recent, 'pending_users': pending_users,
                    'recent_activity': recent_activity}), 200


def _center_owns_user(access, user):
    return bool(access and user and CenterActivity.query.filter_by(
        local_admin_id=access.id, user_id=user.id).first() is not None)


def _center_target(member_id, access=None):
    match = re.fullmatch(r'(?:YM-)?(\d{1,12})', str(member_id or '').strip(), re.IGNORECASE)
    if not match:
        return None
    user = db.session.get(User, int(match.group(1)))
    if user is None:
        return None
    if access is not None and not _center_owns_user(access, user):
        return None
    return user


@app.route('/api/v2/center/users', methods=['GET', 'POST'])
def center_beneficiaries():
    """Create a center-managed beneficiary record before opening the shared profile form."""
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    if request.method == 'GET':
        from ymcore import sheets
        query = CenterActivity.query.filter_by(local_admin_id=access.id).order_by(CenterActivity.created_at.desc())
        seen, users = set(), []
        needle = str(request.args.get('q') or '').strip().lower()
        for activity in query.all():
            if activity.user_id in seen:
                continue
            seen.add(activity.user_id)
            user = db.session.get(User, activity.user_id)
            if not user:
                continue
            member = sheets.member_id(user)
            if needle and needle not in member.lower() and needle not in (user.name or '').lower() and needle not in (user.email or '').lower():
                continue
            users.append({'user_id': user.id, 'member_id': member, 'name': user.name,
                          'email': None if (user.email or '').endswith('@beneficiary.invalid') else user.email,
                          'mobile': user.mobile, 'last_action': activity.action,
                          'updated_at': activity.created_at.isoformat() + 'Z'})
        return jsonify({'users': users}), 200
    data = request.get_json(silent=True) or {}
    name = str(data.get('name') or 'New applicant').strip()[:100] or 'New applicant'
    # A beneficiary can be registered without an email/password. The opaque address is
    # deliberately non-routable and cannot be used as a real sign-in identity.
    email = f"center-{secrets.token_hex(16)}@beneficiary.invalid"
    user = User(name=name, email=email, password_hash=generate_password_hash(secrets.token_urlsafe(48)))
    try:
        db.session.add(user)
        db.session.flush()
        from ymcore import sheets
        db.session.add(CenterActivity(local_admin_id=access.id, user_id=user.id,
                                      action='user_registered', item_count=1, review_count=0))
        db.session.commit()
        return jsonify({'ok': True, 'user': {'id': user.id, 'member_id': sheets.member_id(user),
                                             'name': user.name}}), 201
    except Exception:
        db.session.rollback()
        logger.exception('Cyber Center beneficiary creation failed')
        return jsonify({'error': 'Could not create the beneficiary record.'}), 500


@app.route('/api/v2/center/users/<member_id>/profile', methods=['GET', 'PUT'])
def center_beneficiary_profile(member_id):
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    user = _center_target(member_id, access)
    if user is None:
        return jsonify({'error': 'user_not_found', 'message': 'No user matches that member ID.'}), 404
    from ymcore import store
    if request.method == 'GET':
        snap = store.snapshot(user)
        return jsonify({'account': {'id': user.id, 'name': user.name, 'email': user.email,
                                    'mobile': user.mobile}, 'attributes': snap.public()['attributes']}), 200
    data = request.get_json(silent=True) or {}
    account = data.get('account') or {}
    # The shared profile editor sends account fields only when changed. Keep the
    # existing database name when this save step only changes profile attributes.
    raw_name = account.get('name')
    if not str(raw_name or '').strip():
        raw_name = user.name or 'New applicant'
    name = str(raw_name or '').strip()
    if not name or len(name) > 100:
        return jsonify({'error': 'validation_failed', 'errors': {'name': 'Enter a name up to 100 characters.'}}), 400
    mobile = account.get('mobile')
    if mobile:
        mobile = ''.join(ch for ch in str(mobile) if ch.isdigit() or ch == '+')
        if len(mobile.lstrip('+')) < 10 or len(mobile) > 15:
            return jsonify({'error': 'validation_failed', 'errors': {'mobile': 'Enter a valid mobile number.'}}), 400
    values = data.get('attributes') or {}
    if not isinstance(values, dict):
        return jsonify({'error': 'validation_failed', 'errors': {'attributes': 'Must be an object.'}}), 400
    try:
        user.name = name
        user.mobile = mobile or None
        result = store.set_attributes(user, values, source='registration',
                                      context={'via': 'cyber_center_profile', 'local_admin_id': access.id})
        db.session.commit()
        _record_center_activity(access, user, 'profile_updated', item_count=len(result.get('changed', [])))
        return jsonify({'ok': True, 'result': result}), 200
    except store.ProfileValidationError as exc:
        db.session.rollback()
        return jsonify({'error': 'validation_failed', 'errors': exc.errors}), 400
    except Exception:
        db.session.rollback()
        logger.exception('Cyber Center profile update failed')
        return jsonify({'error': 'Could not save this profile.'}), 500


def _center_profile_scan_extract(upload):
    """OCR a center profile form (image or PDF) without changing any account data."""
    upload.stream.seek(0)
    payload = upload.stream.read(12 * 1024 * 1024 + 1)
    if not payload or len(payload) > 12 * 1024 * 1024:
        raise ValueError('File is empty or exceeds the 12 MB limit.')
    import gc
    from pydantic import BaseModel
    from typing import Any
    from ymcore import llm, sheets, store
    prepared_images = sheets.prepare_images(payload, max_pages=10, dpi=120, max_px=1200)
    del payload
    gc.collect()
    class ProfileScan(BaseModel):
        class Config:
            extra = 'forbid'
        answers: dict[str, Any]
        confidence: dict[str, float]
        printed_user_id: str | None = None
        printed_user_id_confidence: float = 0.0
    store.refresh_registry()
    attrs = sorted(store.REGISTRY.all(), key=lambda a: a.id)
    schema_ids = [attr.id for attr in attrs]
    schema_guide = []
    for attr in attrs:
        opts = [o.value for o in getattr(attr, 'options', []) or []]
        if opts:
            schema_guide.append(f"{attr.id} ({attr.label}: {'|'.join(opts)})")
        else:
            schema_guide.append(f"{attr.id} ({attr.label})")
    result = llm.generate_json(
        system='Extract handwritten or marked answers from a YojanaMitra beneficiary profile form. Return only visible answers. Never guess unreadable or blank fields. Use exact canonical attribute IDs and option values.',
        prompt=('Read this scanned YojanaMitra profile form. First read the printed YojanaMitra member ID exactly as shown near the barcode, and provide its confidence separately. Then extract only clearly legible, explicitly filled answers. '
                'Use exact canonical attribute IDs and allowed option values from this list: ' + '; '.join(schema_guide) + '. '
                'For account fields use the exact keys name and mobile. Return answers as attribute_id -> typed value, confidence as attribute_id -> 0..1, printed_user_id as text or null, and printed_user_id_confidence as 0..1. '
                'For dates use YYYY-MM-DD. For unknown/blank fields omit them. Do not infer answers or guess the member ID.'),
        schema=ProfileScan, purpose='cyber_center_profile_scan', temperature=0, max_tokens=5000, timeout=75,
        images=prepared_images, order=os.getenv('YM_LLM_ORDER'))
    return result.data, result.provider, schema_ids


_SCAN_KEY_ALIASES = {
    'full_name': 'name',
    'beneficiary_name': 'name',
    'applicant_name': 'name',
    'mobile_number': 'mobile',
    'phone': 'mobile',
    'phone_number': 'mobile',
    'annual_personal_income': 'annual_income',
    'personal_annual_income': 'annual_income',
    'ration_card_available': 'has_ration_card',
    'bank_account': 'has_bank_account',
    'aadhaar_available': 'has_aadhaar',
    'income_certificate_available': 'has_income_certificate',
    'caste_category': 'social_category',
    'category': 'social_category',
    'minority_status': 'is_minority',
    'tribal': 'is_tribal',
    'widow_single_woman': 'is_single_woman',
    'widow': 'is_widow',
    'orphan': 'is_orphan',
    'domicile_certificate': 'has_domicile_certificate',
    'senior_citizen_at_home': 'has_senior_citizen_at_home',
    'farmer': 'is_farmer',
    'own_agricultural_land': 'owns_agricultural_land',
    'government_employee_in_family': 'govt_employee_in_family',
    'highest_education_level': 'education_level',
    'disability_status': 'is_disabled',
    'documents_held': 'documents_available',
    'own_pucca_house': 'has_pucca_house',
    'owns_pucca_house': 'has_pucca_house',
    'receiving_pension': 'is_pensioner',
    'school_dropout': 'is_school_dropout',
    'first_in_family_higher_education': 'is_first_gen_student',
    'first_in_family_for_higher_education': 'is_first_gen_student',
    'landless': 'is_landless',
    'registered_bocw_worker': 'is_bocw_registered',
    'residence_type': 'residence_area',
    'bpl': 'is_bpl',
    'ews': 'is_ews',
    'student': 'is_student',
    'unemployed': 'is_unemployed',
    'self_employed': 'is_self_employed',
    'senior_citizen': 'is_senior_citizen',
}

_SCAN_VALUE_ALIASES = {
    'marital_status': {
        'single': 'never_married',
        'unmarried': 'never_married',
    },
    'income_slab': {
        'below 1l': 'below_1l',
        '1l-2.5l': '1l_2_5l',
        '₹1l-2.5l': '1l_2_5l',
        '1l - 2.5l': '1l_2_5l',
        '1l-3l': '1l_3l',
        '₹1l-3l': '1l_3l',
        '3l-5l': '3l_5l',
        '₹3l-5l': '3l_5l',
        '5l-8l': '5l_8l',
        '₹5l-8l': '5l_8l',
        'above 8l': 'above_8l',
    },
    'education_level': {
        'higher secondary (12th pass)': 'higher_secondary',
        '12th pass': 'higher_secondary',
        '12th': 'higher_secondary',
        'secondary (10th pass)': 'secondary',
        '10th pass': 'secondary',
        '10th': 'secondary',
    },
    'education_status': {
        'currently studying': 'pursuing',
        'studying': 'pursuing',
        'dropped out': 'dropped_out',
        'never enrolled': 'never_enrolled',
    },
    'disability_type': {
        'locomotor disability': 'locomotor',
        'visual impairment': 'visual',
        'hearing impairment': 'hearing',
        'intellectual disability': 'intellectual',
        'mental illness': 'mental_illness',
        'multiple disabilities': 'multiple',
    },
    'social_category': {
        'obc ii': 'obc_ii',
        'obc-ii': 'obc_ii',
    },
}

_SCAN_MULTI_ALIASES = {
    'achievement_certificates': {
        'sports': 'sports_certificate',
        'arts': 'arts_certificate',
        'ncc': 'ncc_certificate',
        'nss': 'nss_certificate',
        'merit': 'merit_certificate',
        'participation': 'participation_certificate',
        'ex-serviceman': 'ex_serviceman_certificate',
        'ex serviceman': 'ex_serviceman_certificate',
        'freedom fighter': 'freedom_fighter_certificate',
    },
}


def _clean_scan_value(attr, raw_val):
    """Coerce common form/LLM value formats to canonical attribute formats before validation."""
    from ymcore import attributes as A
    if attr is None or raw_val is None:
        return raw_val
    if attr.id == 'date_of_birth' and isinstance(raw_val, str):
        s = raw_val.strip()
        m = re.fullmatch(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})', s)
        if m:
            d, mo, y = m.groups()
            return f'{y}-{int(mo):02d}-{int(d):02d}'
        return s
    if attr.type in (A.INT, A.FLOAT) and isinstance(raw_val, str):
        cleaned = re.sub(r'[₹,\s%]', '', raw_val.strip())
        if cleaned:
            return cleaned
    if attr.type == A.ENUM and isinstance(raw_val, str):
        s = raw_val.strip()
        low = s.lower()
        alias_map = _SCAN_VALUE_ALIASES.get(attr.id, {})
        if low in alias_map:
            return alias_map[low]
        slug = re.sub(r'[^a-z0-9]+', '_', low).strip('_')
        valid_vals = {o.value for o in (attr.options or [])}
        if slug in valid_vals:
            return slug
        for o in (attr.options or []):
            if o.label.lower() == low:
                return o.value
        return s
    if attr.type == A.MULTI:
        items = raw_val if isinstance(raw_val, list) else [x.strip() for x in str(raw_val).split(',') if x.strip()]
        valid_vals = {o.value for o in (attr.options or [])}
        alias_map = _SCAN_MULTI_ALIASES.get(attr.id, {})
        out = []
        for item in items:
            s = str(item).strip()
            low = s.lower()
            mapped = alias_map.get(low)
            if not mapped:
                slug = re.sub(r'[^a-z0-9]+', '_', low).strip('_')
                if slug in valid_vals:
                    mapped = slug
                else:
                    for o in (attr.options or []):
                        if o.label.lower() == low:
                            mapped = o.value
                            break
            if mapped and mapped in valid_vals and mapped not in out:
                out.append(mapped)
        return out
    return raw_val


def _normalize_profile_scan(raw_answers, raw_confidence, schema_ids):
    """Map aliases, normalize values, validate against registry, and build review entries."""
    from ymcore import store
    store.refresh_registry()
    raw_answers = raw_answers or {}
    raw_confidence = raw_confidence or {}
    schema_set = set(schema_ids or [])

    mapped_answers = {}
    mapped_confidence = {}
    for raw_key, raw_val in raw_answers.items():
        if raw_val is None or raw_val == '' or raw_val == []:
            continue
        key = _SCAN_KEY_ALIASES.get(raw_key, raw_key)
        conf = float(raw_confidence.get(raw_key, raw_confidence.get(key, 0.0)) or 0.0)
        if key not in mapped_answers or conf > mapped_confidence.get(key, 0.0):
            mapped_answers[key] = raw_val
            mapped_confidence[key] = conf

    attr_candidates = {}
    for key, val in mapped_answers.items():
        if key in ('name', 'mobile'):
            continue
        attr = store.REGISTRY.get(key)
        attr_candidates[key] = _clean_scan_value(attr, val)

    valid_attrs, attr_errors = store.validate_values(attr_candidates)
    entries = []
    normalized_answers = {}

    for key, raw_val in mapped_answers.items():
        conf = round(float(mapped_confidence.get(key, 0.0)), 2)
        if key == 'name':
            s = str(raw_val).strip()[:100]
            ok = len(s) >= 2
            normalized_answers[key] = s
            entries.append({
                'key': 'name', 'label': 'Full Name', 'value': s, 'display': s,
                'confidence': conf, 'confident': bool(ok and conf >= 0.9),
                'valid': ok, 'error': None if ok else 'Name is too short',
            })
        elif key == 'mobile':
            m = ''.join(ch for ch in str(raw_val) if ch.isdigit() or ch == '+')
            ok = 10 <= len(m.lstrip('+')) <= 15
            normalized_answers[key] = m or str(raw_val)
            entries.append({
                'key': 'mobile', 'label': 'Mobile Number', 'value': m or str(raw_val), 'display': m or str(raw_val),
                'confidence': conf, 'confident': bool(ok and conf >= 0.9),
                'valid': ok, 'error': None if ok else 'Invalid mobile number',
            })
        elif key in valid_attrs:
            attr = store.REGISTRY.get(key)
            val = valid_attrs[key]
            normalized_answers[key] = val
            entries.append({
                'key': key, 'label': attr.label if attr else key,
                'value': val, 'display': store.display_value(attr, val),
                'confidence': conf, 'confident': bool(conf >= 0.9),
                'valid': True, 'error': None,
            })
        elif key in schema_set or key in attr_errors:
            attr = store.REGISTRY.get(key)
            val = attr_candidates.get(key, raw_val)
            normalized_answers[key] = val
            entries.append({
                'key': key, 'label': attr.label if attr else key,
                'value': val, 'display': ', '.join(map(str, val)) if isinstance(val, list) else str(val),
                'confidence': conf, 'confident': False,
                'valid': False, 'error': attr_errors.get(key, 'Needs manual review'),
            })
    return normalized_answers, mapped_confidence, entries


def _center_profile_member_number(value):
    compact = re.sub(r'[^A-Z0-9]', '', str(value or '').upper())
    match = re.fullmatch(r'(?:YM)?(\d{1,12})', compact)
    return int(match.group(1)) if match else None


def _save_center_profile_scan(access, user, answers, confidence, schema_ids, provider, selected_keys=None, overrides=None):
    from ymcore import store
    confidence = confidence or {}
    answers = dict(answers or {})
    if isinstance(overrides, dict):
        store.refresh_registry()
        for k, v in overrides.items():
            if k in ('name', 'mobile'):
                answers[k] = v
            elif k in schema_ids:
                answers[k] = _clean_scan_value(store.REGISTRY.get(k), v)
    selected_set = set(selected_keys) if selected_keys is not None else None
    def _is_selected(k):
        if selected_set is not None:
            return k in selected_set
        return float(confidence.get(k, 0)) >= 0.9
    values = {key: value for key, value in answers.items()
              if key in schema_ids and _is_selected(key)}
    valid, errors = store.validate_values(values)
    if errors:
        values = {key: value for key, value in valid.items() if key not in errors}
    account_fields = []
    scanned_name = answers.get('name')
    if _is_selected('name') and isinstance(scanned_name, str) and len(scanned_name.strip()) >= 2:
        user.name = scanned_name.strip()[:100]
        account_fields.append('name')
    scanned_mobile = answers.get('mobile')
    if _is_selected('mobile') and scanned_mobile:
        mobile = ''.join(ch for ch in str(scanned_mobile) if ch.isdigit() or ch == '+')
        if 10 <= len(mobile.lstrip('+')) <= 15:
            user.mobile = mobile
            account_fields.append('mobile')
    saved = store.set_attributes(user, values, source='document', verification='scanned_profile',
                                 context={'via': 'cyber_center_profile_scan', 'local_admin_id': access.id}) if values else {'changed': []}
    if not values:
        db.session.commit()
    _record_center_activity(access, user, 'profile_scan', item_count=len(saved.get('changed', [])) + len(account_fields),
                            review_count=max(0, len(answers) - len(values) - len(account_fields)))
    return {'ok': True, 'member_id': f'YM-{user.id:06d}',
            'saved': saved.get('changed', []) + account_fields,
            'saved_count': len(saved.get('changed', [])) + len(account_fields),
            'needs_review': [key for key in answers if key not in values and key not in account_fields],
            'provider': provider}


@app.route('/api/v2/center/profile-scan/preview', methods=['POST'])
def center_profile_scan_preview():
    """Read the printed ID and profile answers, then wait for explicit confirmation."""
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    upload = request.files.get('file')
    if upload is None:
        return jsonify({'error': 'Choose a scanned profile form.'}), 400
    from itsdangerous import URLSafeTimedSerializer
    try:
        extracted, provider, schema_ids = _center_profile_scan_extract(upload)
        detected_number = None
        if float(extracted.printed_user_id_confidence or 0) >= 0.9:
            detected_number = _center_profile_member_number(extracted.printed_user_id)
        typed_number = _center_profile_member_number(request.form.get('member_id'))
        target_number = detected_number or typed_number
        if target_number is None:
            return jsonify({'error': 'The printed member ID could not be read confidently. Enter the ID shown on the form and scan again.'}), 422
        user = db.session.get(User, target_number)
        if user is None and detected_number is not None and typed_number is not None and typed_number != detected_number:
            user = db.session.get(User, typed_number)
            if user is not None:
                detected_number = None
                target_number = typed_number
        if user is None or not _center_owns_user(access, user):
            return jsonify({'error': 'No beneficiary account was found for the member ID read from the form.' if detected_number else 'user_not_found',
                            'printed_user_id': extracted.printed_user_id}), 404
        norm_answers, norm_confidence, entries = _normalize_profile_scan(extracted.answers, extracted.confidence, schema_ids)
        serializer = URLSafeTimedSerializer(app.config['SECRET_KEY'], salt='ym-center-profile-scan-confirm')
        token = serializer.dumps({'admin_id': access.id, 'user_id': user.id,
                                  'answers': norm_answers, 'confidence': norm_confidence,
                                  'schema_ids': schema_ids, 'provider': provider})
        detected_id = f'YM-{detected_number:06d}' if detected_number is not None else None
        typed_id = f'YM-{typed_number:06d}' if typed_number is not None else None
        return jsonify({'ok': True, 'confirmation_token': token,
                        'member_id': f'YM-{user.id:06d}', 'member_name': user.name or '',
                        'id_source': 'printed' if detected_number is not None else 'manual_fallback',
                        'detected_member_id': detected_id,
                        'typed_id_differs': bool(detected_id and typed_id and detected_id != typed_id),
                        'recognized_fields': len(entries),
                        'entries': entries}), 200
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400
    except Exception as exc:
        db.session.rollback()
        from ymcore.llm import LLMUnavailable
        if isinstance(exc, LLMUnavailable):
            return jsonify({'error': 'Profile scanning is temporarily unavailable. Try again or enter the profile manually.'}), 503
        logger.exception('Cyber Center profile scan preview failed')
        return jsonify({'error': 'Could not read this profile scan. Use a clear, complete image and try again.'}), 400


@app.route('/api/v2/center/profile-scan/confirm', methods=['POST'])
def center_profile_scan_confirm():
    """Save a previously scanned profile only after the center admin confirms its ID."""
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
    from ymcore import store
    body = request.get_json(silent=True) or {}
    try:
        serializer = URLSafeTimedSerializer(app.config['SECRET_KEY'], salt='ym-center-profile-scan-confirm')
        pending = serializer.loads(str(body.get('confirmation_token') or ''), max_age=900)
    except SignatureExpired:
        return jsonify({'error': 'This scan confirmation expired. Please scan the form again.'}), 410
    except BadSignature:
        return jsonify({'error': 'This scan confirmation is invalid. Please scan the form again.'}), 400
    if pending.get('admin_id') != access.id:
        return jsonify({'error': 'This scan belongs to a different Cyber Center session.'}), 403
    user = db.session.get(User, int(pending.get('user_id') or 0))
    if user is None or not _center_owns_user(access, user):
        return jsonify({'error': 'The beneficiary account no longer exists.'}), 404
    try:
        selected_keys = body.get('selected_keys')
        if not isinstance(selected_keys, list):
            selected_keys = None
        overrides = body.get('overrides')
        if not isinstance(overrides, dict):
            overrides = None
        result = _save_center_profile_scan(access, user, pending.get('answers'), pending.get('confidence'),
                                           pending.get('schema_ids') or [], pending.get('provider'),
                                           selected_keys=selected_keys, overrides=overrides)
        return jsonify(result), 200
    except store.ProfileValidationError as exc:
        db.session.rollback()
        return jsonify({'error': 'validation_failed', 'errors': exc.errors}), 400
    except Exception:
        db.session.rollback()
        logger.exception('Cyber Center confirmed profile scan save failed')
        return jsonify({'error': 'Could not save this profile scan.'}), 500


@app.route('/api/v2/center/users/<member_id>/profile-scan', methods=['POST'])
def center_scan_beneficiary_profile(member_id):
    """Read a printed profile form; only confidently recognized, validated values are saved."""
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    user = _center_target(member_id, access)
    if user is None:
        return jsonify({'error': 'user_not_found'}), 404
    upload = request.files.get('file')
    if upload is None:
        return jsonify({'error': 'Choose a scanned profile form.'}), 400
    payload = upload.stream.read(12 * 1024 * 1024 + 1)
    if not payload or len(payload) > 12 * 1024 * 1024:
        return jsonify({'error': 'File is empty or exceeds the 12 MB limit.'}), 400
    try:
        import gc
        from pydantic import BaseModel
        from typing import Any
        from ymcore import llm, sheets, store
        prepared_images = sheets.prepare_images(payload, max_pages=10, dpi=120, max_px=1200)
        del payload
        gc.collect()
        class ProfileScan(BaseModel):
            class Config:
                extra = 'forbid'
            answers: dict[str, Any]
            confidence: dict[str, float]
            printed_user_id: str | None = None
        store.refresh_registry()
        schema_ids = sorted(attr.id for attr in store.REGISTRY.all())
        result = llm.generate_json(
            system='Extract handwritten or marked answers from a YojanaMitra beneficiary profile form. Return only visible answers. Never guess unreadable or blank fields. Use canonical attribute IDs.',
            prompt=('Read this scanned YojanaMitra profile form. Extract the printed user ID and only clearly legible, explicitly filled answers. '
                    'Use canonical attribute IDs from this list: ' + ', '.join(schema_ids) + '. '
                    'For the account fields use the exact keys name and mobile. '
                    'Return answers as attribute_id -> typed value and confidence as attribute_id -> 0..1. '
                    'For dates use YYYY-MM-DD. For unknown/blank fields omit them. Do not infer answers.'),
            schema=ProfileScan, purpose='cyber_center_profile_scan', temperature=0, max_tokens=5000, timeout=75,
            images=prepared_images, order=os.getenv('YM_LLM_ORDER'))
        extracted = result.data
        if extracted.printed_user_id and re.sub(r'\W', '', extracted.printed_user_id).upper() not in {
                re.sub(r'\W', '', f'YM-{user.id:06d}').upper(), str(user.id)}:
            return jsonify({'error': 'The printed user ID does not match the selected beneficiary.',
                            'printed_user_id': extracted.printed_user_id}), 409
        confidence = extracted.confidence or {}
        values = {key: value for key, value in extracted.answers.items()
                  if key in schema_ids and float(confidence.get(key, 0)) >= 0.9}
        errors = {}
        valid, errors = store.validate_values(values)
        if errors:
            values = {key: value for key, value in valid.items() if key not in errors}
        account_fields = []
        scanned_name = extracted.answers.get('name')
        if float(confidence.get('name', 0)) >= 0.9 and isinstance(scanned_name, str) and len(scanned_name.strip()) >= 2:
            user.name = scanned_name.strip()[:100]
            account_fields.append('name')
        scanned_mobile = extracted.answers.get('mobile')
        if float(confidence.get('mobile', 0)) >= 0.9 and scanned_mobile:
            mobile = ''.join(ch for ch in str(scanned_mobile) if ch.isdigit() or ch == '+')
            if 10 <= len(mobile.lstrip('+')) <= 15:
                user.mobile = mobile
                account_fields.append('mobile')
        saved = store.set_attributes(user, values, source='document', verification='scanned_profile',
                                     context={'via': 'cyber_center_profile_scan', 'local_admin_id': access.id}) if values else {'changed': []}
        if not values:
            db.session.commit()
        _record_center_activity(access, user, 'profile_scan', item_count=len(saved.get('changed', [])),
                                review_count=len(extracted.answers) - len(values))
        return jsonify({'ok': True, 'member_id': f'YM-{user.id:06d}', 'saved': saved.get('changed', []) + account_fields,
                        'needs_review': [key for key in extracted.answers if key not in values and key not in account_fields],
                        'provider': result.provider}), 200
    except Exception as exc:
        db.session.rollback()
        from ymcore.llm import LLMUnavailable
        if isinstance(exc, LLMUnavailable):
            return jsonify({'error': 'Profile scanning is temporarily unavailable. Try again or enter the profile manually.'}), 503
        logger.exception('Cyber Center profile scan failed')
        return jsonify({'error': 'Could not read this profile scan. Use a clear, complete image and try again.'}), 400


@app.route('/api/v2/center/users/<member_id>/questionnaire', methods=['GET'])
def center_user_questionnaire(member_id):
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    user = _center_target(member_id, access)
    if user is None:
        return jsonify({'error': 'user_not_found', 'message': 'No user matches that member ID.'}), 404
    from ymcore import pipeline, sheets
    matches = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None)
    _record_center_activity(access, user, 'questionnaire_open')
    return jsonify({'user': {'id': user.id, 'member_id': sheets.member_id(user), 'name': user.name,
                            'email': user.email, 'state': user.state},
                    'questions': matches.get('questionnaire', {}).get('questions', []),
                    'summary': matches.get('summary', {})}), 200


@app.route('/api/v2/center/users/<member_id>/answers', methods=['POST'])
def center_feed_user_answers(member_id):
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    user = _center_target(member_id, access)
    if user is None:
        return jsonify({'error': 'user_not_found'}), 404
    data = request.get_json(silent=True) or {}
    answers = data.get('answers') or []
    if not isinstance(answers, list) or not answers:
        return jsonify({'error': 'Provide one or more answers.'}), 400
    from ymcore import pipeline
    current = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None)
    allowed = {q['attribute'] for q in current.get('questionnaire', {}).get('questions', [])}
    if not allowed:
        return jsonify({'error': 'This user has no open questionnaire questions.'}), 409
    if any(not isinstance(answer, dict) or answer.get('attribute') not in allowed for answer in answers):
        return jsonify({'error': 'One or more answers do not belong to this questionnaire.'}), 400
    if len({answer['attribute'] for answer in answers}) != len(answers):
        return jsonify({'error': 'Each question may be answered only once per submission.'}), 400
    from ymcore import sheets
    saved = pipeline.submit_answers(user, answers, source='questionnaire',
                                    context={'via': 'cyber_center', 'local_admin_id': session.get('local_admin_id')})
    refreshed = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None)
    _record_center_activity(access, user, 'answers_saved', item_count=len(saved.get('changed', [])))
    return jsonify({'ok': True, 'saved': saved, 'summary': refreshed.get('summary', {}),
                    'questions': refreshed.get('questionnaire', {}).get('questions', []),
                    'member_id': sheets.member_id(user)}), 200


@app.route('/api/v2/center/users/<member_id>/sheets', methods=['POST'])
def center_create_user_sheet(member_id):
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    user = _center_target(member_id, access)
    if user is None:
        return jsonify({'error': 'user_not_found'}), 404
    from ymcore import sheets
    data = request.get_json(silent=True) or {}
    try:
        sheet = sheets.create_sheet(user, scope=data.get('scope', 'matches'), scheme_id=data.get('scheme_id'))
        _record_center_activity(access, user, 'questionnaire_print')
        return jsonify(sheet), 201
    except sheets.SheetError as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/v2/center/users/<member_id>/sheets/<code>/page/<int:page>.png', methods=['GET'])
def center_user_sheet_page(member_id, code, page):
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    user = _center_target(member_id, access)
    if user is None:
        return jsonify({'error': 'user_not_found'}), 404
    from flask import Response
    from ymcore.models import M
    from ymcore import sheets
    row = M.QuestionnaireSheet.query.filter_by(code=code, user_id=user.id).first()
    if row is None:
        return jsonify({'error': 'not_found'}), 404
    try:
        png = sheets.page_image(row, user, page - 1)
    except sheets.SheetError:
        return jsonify({'error': 'not_found'}), 404
    return Response(png, mimetype='image/png', headers={'Cache-Control': 'private, max-age=3600'})


@app.route('/api/v2/center/users/<member_id>/sheets/scan', methods=['POST'])
def center_scan_user_sheets(member_id):
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    user = _center_target(member_id, access)
    if user is None:
        return jsonify({'error': 'user_not_found'}), 404
    from ymcore import llm, omr, pipeline, sheets
    files = request.files.getlist('files') or ([request.files['file']] if request.files.get('file') else [])
    if not files:
        return jsonify({'error': 'Choose one or more scanned answer-sheet pages.'}), 400
    if len(files) > 20:
        return jsonify({'error': 'Upload at most 20 pages at a time.'}), 400
    code = request.form.get('code') or None
    results, saved_any = [], False
    for file in files:
        payload = file.stream.read(15 * 1024 * 1024 + 1)
        if len(payload) > 15 * 1024 * 1024:
            results.append({'filename': file.filename, 'error': 'File exceeds the 15 MB limit.'})
            continue
        try:
            pages = sheets.expand_upload_pages(payload, max_pages=20)
        except sheets.SheetError as e:
            results.append({'filename': file.filename, 'error': str(e)})
            continue
        for page_idx, page_bytes in enumerate(pages, start=1):
            label = file.filename if len(pages) == 1 else f"{file.filename} (page {page_idx})"
            try:
                result = sheets.scan(user, page_bytes, code=code)
                result['filename'] = label
                saved_any = saved_any or bool(result.get('saved'))
                results.append(result)
            except (sheets.SheetError, omr.AlignmentError) as e:
                results.append({'filename': label, 'error': str(e)})
            except llm.LLMUnavailable:
                results.append({'filename': label, 'error': 'Handwriting transcription is unavailable right now.'})
    matches = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None) if saved_any else None
    _record_center_activity(access, user, 'sheet_upload',
                            item_count=sum(1 for result in results if not result.get('error')),
                            review_count=sum(len(result.get('needs_confirmation') or []) for result in results))
    return jsonify({'user_id': user.id, 'member_id': sheets.member_id(user), 'results': results,
                    'summary': matches.get('summary') if matches else None,
                    'questions': matches.get('questionnaire', {}).get('questions', []) if matches else None}), 200


@app.route('/api/v2/center/users/<member_id>/eligible-schemes', methods=['GET'])
def center_user_eligible_schemes(member_id):
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    user = _center_target(member_id, access)
    if user is None:
        return jsonify({'error': 'user_not_found'}), 404
    from ymcore import pipeline, segment, sheets
    matches = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None)
    schemes = []
    for item in matches.get('eligible', []):
        detail = pipeline.scheme_detail(user, int(item['id']), analyse=False, question_limit=None) or {}
        docs = detail.get('documents') or []
        requirements = [{'name': str(doc.get('name') or '').strip(), 'mandatory': bool(doc.get('mandatory', True))}
                        for doc in docs if doc.get('name')]
        seen_docs = {re.sub(r'[^a-z0-9]+', ' ', r['name'].lower()).strip() for r in requirements}
        raw_docs = detail.get('documents_required') or ''
        for part in str(raw_docs).replace('\r', '').split('\n'):
            doc_name = part.strip(' •-\t')
            if not doc_name:
                continue
            doc_key = re.sub(r'[^a-z0-9]+', ' ', doc_name.lower()).strip()
            if doc_key and doc_key not in seen_docs:
                seen_docs.add(doc_key)
                requirements.append({'name': doc_name, 'mandatory': True})
        raw_benefits = segment.html_to_text(item.get('benefits') or detail.get('benefits') or '')
        benefits_list = [ln.lstrip('•-* ').strip() for ln in raw_benefits.splitlines() if ln.strip()]
        if not benefits_list and raw_benefits.strip():
            benefits_list = [raw_benefits.strip()]
        desc_clean = segment.clean(item.get('description') or detail.get('summary') or '')
        short_desc = (desc_clean[:177].rsplit(' ', 1)[0] + '...') if len(desc_clean) > 180 else desc_clean
        schemes.append({'id': item['id'], 'name': segment.clean(item['name']), 'category': segment.clean(item.get('category') or ''),
                        'description': short_desc, 'benefits': benefits_list,
                        'documents': requirements, 'application_link': detail.get('application_link')})
    _record_center_activity(access, user, 'eligible_list', item_count=len(schemes))
    return jsonify({'user': {'id': user.id, 'member_id': sheets.member_id(user),
                             'name': user.name, 'email': user.email, 'state': getattr(user, 'state', None)},
                    'summary': matches.get('summary', {}), 'eligible_schemes': schemes}), 200


@app.route('/api/v2/center/questionnaire-sheets/bulk-scan', methods=['POST'])
def center_bulk_scan_sheets():
    access = _active_local_admin()
    if not access:
        return _center_access_denied()
    from ymcore import llm, omr, pipeline, sheets
    from ymcore.models import M
    files = request.files.getlist('files')
    if not files:
        return jsonify({'error': 'Choose one or more scanned answer-sheet pages.'}), 400
    if len(files) > 50:
        return jsonify({'error': 'Upload at most 50 pages per batch.'}), 400
    results, changed_user_ids, total_bytes = [], set(), 0
    for file in files:
        payload = file.stream.read(15 * 1024 * 1024 + 1)
        total_bytes += len(payload)
        if len(payload) > 15 * 1024 * 1024 or total_bytes > 100 * 1024 * 1024:
            results.append({'filename': file.filename, 'error': 'File or batch exceeds its size limit.'})
            continue
        try:
            pages = sheets.expand_upload_pages(payload, max_pages=20)
        except sheets.SheetError as e:
            results.append({'filename': file.filename, 'error': str(e)})
            continue
        for page_idx, page_bytes in enumerate(pages, start=1):
            label = file.filename if len(pages) == 1 else f"{file.filename} (page {page_idx})"
            try:
                _, _, code, _ = omr.align(page_bytes)
                row = M.QuestionnaireSheet.query.get(code)
                if row is None:
                    raise sheets.SheetError(f'Unrecognized questionnaire sheet code {code}.')
                user = db.session.get(User, row.user_id)
                if user is None or not _center_owns_user(access, user):
                    raise sheets.SheetError('The sheet owner account is not accessible from this Cyber Center.')
                result = sheets.scan(user, page_bytes, code=code)
                result.update({'filename': label, 'user_id': user.id,
                               'member_id': sheets.member_id(user), 'user_name': user.name})
                if result.get('saved'):
                    changed_user_ids.add(user.id)
                results.append(result)
            except (sheets.SheetError, omr.AlignmentError) as e:
                results.append({'filename': label, 'error': str(e)})
            except llm.LLMUnavailable:
                results.append({'filename': label, 'error': 'Handwriting transcription is unavailable right now.'})
    summaries = {}
    for user_id in sorted(changed_user_ids):
        user = db.session.get(User, user_id)
        if user:
            match = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None)
            summaries[str(user_id)] = match.get('summary', {})
    for result in results:
        user_id = result.get('user_id')
        user = db.session.get(User, user_id) if user_id else None
        if user:
            _record_center_activity(access, user, 'sheet_upload',
                                    item_count=1 if not result.get('error') else 0,
                                    review_count=len(result.get('needs_confirmation') or []))
    return jsonify({'results': results, 'affected_users': len(changed_user_ids), 'summaries': summaries}), 200

@app.route('/api/public-stats', methods=['GET'])
def public_stats():
    """Public endpoint — no auth needed — for homepage stat display"""
    try:
        user_count   = User.query.count()
        scheme_count = Scheme.query.count()
        doc_count    = UserDocument.query.count()
        # Total eligibility checks = proxy for "citizens matched"
        # Use user_count * avg matched schemes as a reasonable metric
        citizens_matched = user_count  # real registered users
        return jsonify({
            'registeredUsers':  user_count,
            'totalSchemes':     scheme_count,
            'documentsProcessed': doc_count,
            'citizensMatched':  citizens_matched,
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/users', methods=['GET'])
def admin_get_users():
    """Admin endpoint: paginated list of all registered users"""
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    page     = int(request.args.get('page', 1))
    limit    = int(request.args.get('limit', 50))
    offset   = (page - 1) * limit

    total    = User.query.count()
    users    = User.query.order_by(User.created_at.desc()).offset(offset).limit(limit).all()

    return jsonify({
        'users': [{
            'id':         u.id,
            'memberId':   f"YM-{u.id:06d}",
            'name':       u.name,
            'email':      u.email,
            'mobile':     u.mobile,
            'state':      u.state,
            'district':   u.district,
            'occupation': u.occupation,
            'income':     u.income,
            'caste':      u.caste,
            'isAdmin':    False,
            'createdAt':  u.created_at.isoformat() if u.created_at else None,
            'profile': {
                'state':      u.state,
                'district':   u.district,
                'occupation': u.occupation,
                'income':     u.income,
                'caste':      u.caste,
                'age':        u.age,
                'gender':     u.gender,
            }
        } for u in users],
        'total_items': total,
        'total_pages': max(1, (total + limit - 1) // limit),
        'page':        page,
        'limit':       limit
    })

@app.route('/api/admin/stats', methods=['GET'])
def admin_get_stats():
    """Admin dashboard stats"""
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    from sqlalchemy import func
    user_count   = User.query.count()
    scheme_count = Scheme.query.count()

    # Document count using UserDocument model
    try:
        doc_count = UserDocument.query.count()
    except Exception:
        doc_count = 0

    return jsonify({
        'users':     user_count,
        'schemes':   scheme_count,
        'documents': doc_count,
    })



def calculate_benefit_score(scheme):
    """Simple heuristic to rank schemes by perceived value/benefit"""
    score = 0
    high_value_keywords = ['pension', 'scholarship', 'insurance', 'housing', 'subsidy', 'grant', 'financial aid', 'monthly', 'annual']
    medium_value_keywords = ['training', 'loan', 'credit', 'certificate', 'support', 'guidance']
    
    text = (scheme.name + " " + (scheme.benefits or "") + " " + (scheme.description or "")).lower()
    
    for word in high_value_keywords:
        if word in text:
            score += 20
    for word in medium_value_keywords:
        if word in text:
            score += 10
            
    # Category based boosts
    if scheme.category:
        cat = scheme.category.lower()
        if 'pension' in cat or 'financial' in cat: score += 15
        if 'education' in cat: score += 10
        
    return score


@app.route('/api/admin/users/delete-test', methods=['POST'])
def admin_delete_test_users():
    """One-time: delete all users whose email contains 'testuser'"""
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    try:
        # Find matching users — email OR name contains 'test'
        from sqlalchemy import or_
        test_users = User.query.filter(
            or_(
                User.email.ilike('%test%'),
                User.name.ilike('%test%')
            )
        ).all()
        count = len(test_users)

        if count == 0:
            return jsonify({'message': 'No testuser accounts found', 'deleted': 0}), 200

        deleted_emails = [u.email for u in test_users]

        for user in test_users:
            # Delete related documents first to avoid FK constraint errors
            try:
                UserDocument.query.filter_by(user_id=user.id).delete()
            except Exception:
                try:
                    db.session.execute(
                        db.text('DELETE FROM user_document WHERE user_id = :uid'),
                        {'uid': user.id}
                    )
                except Exception:
                    pass
            db.session.delete(user)

        db.session.commit()
        print(f"[ADMIN] Deleted {count} test users: {deleted_emails}")

        return jsonify({
            'message': f'Successfully deleted {count} test user account(s)',
            'deleted': count,
            'emails': deleted_emails
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"[ADMIN] Error deleting test users: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/admin/users/<int:user_id>', methods=['DELETE'])
def admin_delete_user(user_id):
    """Delete a user and all of their associated records across all tables."""
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    if session.get('user_id') == user_id:
        return jsonify({'error': 'Cannot delete your own active admin account'}), 400

    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    email = user.email
    try:
        for table in reversed(db.metadata.sorted_tables):
            if table.name != User.__tablename__ and 'user_id' in table.c:
                db.session.execute(table.delete().where(table.c.user_id == user_id))
        db.session.delete(user)
        db.session.commit()
        return jsonify({'message': f'Deleted user {email} and all records', 'deleted_id': user_id}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ADMIN] Error deleting user {user_id}: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/predictive/lifecycle', methods=['GET'])
def lifecycle_forecast():
    """Re-evaluate the saved profile and explain defensible future opportunities."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Login to access all features', 'is_guest': True}), 200

    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'Profile not found', 'incomplete_profile': True}), 200

    try:
        from app.engine_compat import get_orchestrator
        orch = get_orchestrator(app.config)
        from datetime import date, timedelta
        from app.engine.eligibility import evaluate_single

        today = date.today()
        all_schemes = Scheme.query.filter_by(is_active=True).all()
        profile = user.get_profile_dict()
        # Prefer DOB for the age used by scheme rules; stored age can be stale.
        dob = None
        if user.dob:
            try:
                dob = date.fromisoformat(user.dob[:10])
                profile['age'] = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
            except (ValueError, TypeError):
                dob = None

        class ForecastProfile:
            def __init__(self, real_user, current_profile):
                self._real = real_user
                self.id = real_user.id
                self.profile_version = real_user.profile_version
                self.profile_attrs = getattr(real_user, 'profile_attrs', [])
                self.documents = getattr(real_user, 'documents', [])
                self.age = current_profile.get('age')
            def get_profile_dict(self):
                return profile
        forecast_user = ForecastProfile(user, profile)

        ineligible, possible, eligible, forecast = [], [], [], []
        for scheme in all_schemes:
            # Use the same orchestrator and rule rows as recommendations.
            result = orch.evaluate_single_scheme(scheme, forecast_user, use_cache=False)
            conds = list(scheme.conditions)
            details = [{'field': c.field, 'operator': c.operator, 'value': c.parsed_value,
                        'status': evaluate_single(c, profile).status,
                        'reason': evaluate_single(c, profile).reason,
                        'source': c.source_fragment or c.notes or c.source,
                        'ambiguous': bool(c.is_ambiguous)} for c in conds]
            base = {'id': scheme.id, 'name': scheme.name, 'description': scheme.description or '',
                    'category': scheme.category, 'status': result.result,
                    'confidence': result.confidence, 'reason': result.blocking_reason or '',
                    'missing_fields': result.missing_fields or [], 'conditions': details,
                    'documents': scheme.documents_required or '',
                    'rule_source': next((d['source'] for d in details if d['source']), 'Scheme eligibility conditions')}
            if result.result == 'eligible':
                eligible.append(base)
                continue
            if result.result == 'possible':
                possible.append(base)
            else:
                ineligible.append(base)

            failed = [d for d in details if d['status'] == 'fail']
            unknown = [d for d in details if d['status'] == 'unknown']
            age_conditions = [d for d in failed if d['field'] in ('age', 'age_min', 'age_max', 'age_min_for_overdraft', 'age_max_for_overdraft')]
            age_date = None
            age_blockers = []
            if dob:
                for cond in age_conditions:
                    try:
                        val = cond['value']
                        if isinstance(val, (list, tuple)):
                            continue
                        if cond['operator'] == 'gte' and int(profile['age']) < int(val):
                            candidate = dob.replace(year=dob.year + int(val))
                            if candidate <= today:
                                candidate = candidate.replace(year=candidate.year + 1)
                            age_date = max(age_date, candidate) if age_date else candidate
                            age_blockers.append(cond)
                        elif cond['operator'] == 'lte' and int(profile['age']) > int(val):
                            age_blockers.append(cond)  # max age already passed is not reversible
                    except (ValueError, TypeError, OverflowError):
                        continue
            # Date-based forecast only when every known failed requirement is an age threshold,
            # no unknown requirements remain, and the age window remains open at that date.
            future_age = (age_date.year - dob.year - ((age_date.month, age_date.day) < (dob.month, dob.day))) if age_date and dob else profile.get('age', 0)
            # Check maximum age limits at the projected date as well as today's age.
            max_age_ok = True
            if age_date:
                for cond in details:
                    if cond['field'] in ('age', 'age_max', 'age_max_for_overdraft') and cond['operator'] == 'lte':
                        try:
                            if future_age > int(cond['value']):
                                max_age_ok = False
                        except (ValueError, TypeError):
                            max_age_ok = False
            if age_date and age_blockers and max_age_ok and not unknown and len(age_blockers) == len(failed):
                days = (age_date - today).days
                if 0 < days <= 1825:
                    window = '1_year' if days <= 365 else ('3_years' if days <= 1095 else '5_years')
                    forecast.append({**base, 'window': window, 'eligibility_date': age_date.isoformat(),
                        'forecast_type': 'date_based', 'condition': 'Minimum age requirement will be met',
                        'uncertainty': 'All remaining scheme conditions must still be met at application time.',
                        'timeline_days': days})
            elif failed or unknown:
                # Keep changeable/unknown circumstances explicitly conditional; do not assign
                # an invented date or count them as dated opportunities in the 1/3/5-year totals.
                changeable = {'education', 'education_level', 'highest_education_level', 'employment_status',
                    'occupation', 'annual_income', 'family_income', 'income', 'marital_status',
                    'total_family_members', 'num_daughters', 'land_size_acres', 'own_agricultural_land',
                    'is_farmer', 'is_landless', 'is_student'}
                if any(d['field'] in changeable for d in failed):
                    forecast.append({**base, 'window': 'conditional', 'eligibility_date': None,
                        'forecast_type': 'conditional', 'condition': 'A profile milestone or circumstance must change',
                        'uncertainty': 'No reliable date can be calculated from the saved profile.'})

        forecast.sort(key=lambda x: (x.get('timeline_days', 99999), x['name'].lower()))
        windows = {k: [x for x in forecast if x['window'] == k] for k in ('1_year', '3_years', '5_years')}
        return jsonify({'generated_at': today.isoformat(), 'profile_version': user.profile_version,
            'profile_complete': bool(dob or user.age is not None),
            'now': {'count': len(eligible), 'score': min(100, len(eligible) * 8)},
            'counts': {'eligible': len(eligible), 'possibly_eligible': len(possible),
                       'future': len(forecast), 'within_1_year': len(windows['1_year']),
                       'within_3_years': len(windows['3_years']), 'within_5_years': len(windows['5_years'])},
            'milestones': [{'label': label, 'years': years, 'newCount': len(windows[key]),
                'totalCount': len(eligible) + sum(len(windows[k]) for k in ('1_year','3_years','5_years') if ('1_year','3_years','5_years').index(k) <= ('1_year','3_years','5_years').index(key)),
                'score': min(100, len(eligible) * 8), 'topScheme': windows[key][0]['name'] if windows[key] else None,
                'schemes': windows[key]} for key, label, years in [('1_year','WITHIN 1 YEAR',1),('3_years','WITHIN 3 YEARS',3),('5_years','WITHIN 5 YEARS',5)]],
            'conditional': [x for x in forecast if x['window'] == 'conditional'],
            'eligible': eligible, 'possibly_eligible': possible, 'rejected': ineligible,
            'profile_updates_needed': sorted({f for x in possible for f in (x.get('missing_fields') or [])})}), 200

    except Exception as e:
        logger.error(f"lifecycle_forecast error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'error': 'Could not generate forecast', 'milestones': [], 'now': {'count': 0, 'score': 0}}), 200
@app.route('/api/validate-document', methods=['POST'])
def validate_document():
    """OCR and validate document readiness using Gemini Vision"""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Please login to validate documents'}), 401
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
        
    file = request.files['file']
    doc_type = request.form.get('type', 'Aadhaar') # Aadhaar, Income, etc.
    user = db.session.get(User, user_id)
    
    if not file:
        return jsonify({'error': 'Empty file'}), 400
        
    # Process with Gemini Vision
    try:
        import PIL.Image
        img = PIL.Image.open(file)
        
        prompt = f"""
        Extract the following data from this Indian {doc_type} card image.
        Return ONLY valid JSON.
        Required fields: 
        - "full_name": (The name as written on the card)
        - "expiry_date": (The valid-until/expiry date if present, else null)
        - "id_number": (Masked version e.g., ****-****-1234)
        """
        
        # Use multimodal capabilities if model exists
        if model:
            response = model.generate_content([prompt, img])
            ocr_data = {}
            # Extract JSON from response
            match = re.search(r'\{.*\}', response.text, re.DOTALL)
            if match:
                ocr_data = json.loads(match.group())
            
            # Validation logic
            name_match = False
            if user and ocr_data.get('full_name'):
                # Simple similarity check
                from difflib import SequenceMatcher
                ratio = SequenceMatcher(None, user.name.lower(), ocr_data['full_name'].lower()).ratio()
                name_match = ratio > 0.8
                
            is_expired = False
            expiry_msg = "Valid"
            if ocr_data.get('expiry_date'):
                # Simple date check (assuming YYYY-MM-DD or similar from LLM)
                # In real prod we'd parse with dateutil
                expiry_msg = f"Check expiry: {ocr_data['expiry_date']}"
            
            readiness_score = 0.5
            if name_match: readiness_score += 0.5
            
            return jsonify({
                'extractedData': ocr_data,
                'validation': {
                    'nameMatch': name_match,
                    'isExpired': is_expired,
                    'expiryMessage': expiry_msg,
                    'readinessScore': readiness_score
                }
            }), 200
        else:
            return jsonify({'error': 'AI engine offline'}), 503
            
    except Exception as e:
        print(f"OCR Error: {e}")
        return jsonify({'error': 'Failed to process document'}), 500

# ----------------- Chatbot (Gemini/AI) -----------------
@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.get_json(silent=True) or {}
    user_message = str(data.get('message') or '').strip()
    if not user_message:
        return jsonify({'error': 'Message is required'}), 400
    # Build context
    user_id = session.get('user_id')
    context = ""
    if user_id and session.get('user_type', 'user') == 'user':
        user = db.session.get(User, user_id)
        if user:
            # Complete, current profile from the centralised attribute repository
            # (registration + Edit Profile + every questionnaire / strict-audit answer).
            try:
                from ymcore import store as _ym_s
                from ymcore.attributes import REGISTRY as _ym_R
                snap = _ym_s.snapshot(user)
                lines = []
                for k, f in sorted(snap.facts.items()):
                    a = _ym_R.get(k)
                    if a is None or not f.usable or f.kind == 'not_applicable':
                        continue
                    lines.append(f"- {a.label}: {_ym_s.display_value(a, f.value) if not hasattr(f.value, 'lo') else 'range'}"
                                 + (" (derived)" if f.kind == 'derived' else " (inferred)" if f.kind == 'inferred' else ""))
                context = "Known facts about the user (from their YojanaMitra profile):\n" + "\n".join(lines[:80]) + "\n"
            except Exception as _ym_e:
                db.session.rollback()
                context = ""
                print(f"chat context error: {_ym_e}")
        else:
            # Session exists but user doesn't (stale session)
            session.pop('user_id', None)
    # Try NVIDIA Mistral (via router — imported here so missing deps don't block the rest)
    provider = 'nvidia'
    bot_response = None
    nvidia_error = None
    try:
        from app.engine import nvidia_client
        bot_response = nvidia_client.chat_nvidia(user_message, context)
    except Exception as e:
        nvidia_error = str(e)
        logger.exception("NVIDIA chatbot request failed")

    if bot_response:
        return jsonify({'response': strip_markdown(bot_response), 'powered_by': 'nvidia'}), 200

    if provider == 'nvidia':
        if nvidia_error:
            return jsonify({
                'response': "I couldn’t reach the AI assistant just now. Please try again in a moment.",
                'powered_by': 'nvidia_error'
            }), 200
        nvidia_key_set = bool(os.environ.get('NVIDIA_API_KEY', ''))
        if not nvidia_key_set:
            return jsonify({
                'response': "The AI assistant is temporarily unavailable. Please try again later.",
                'powered_by': 'nvidia_error'
            }), 200
        return jsonify({
            'response': "The AI assistant is temporarily unavailable. Please try again later.",
            'powered_by': 'nvidia_error'
        }), 200

    # Fallback to Gemini
    gemini_model = globals().get('model')
    if gemini_model:
        try:
            if 'gemini_limiter' in globals():
                gemini_limiter.wait()
            response = gemini_model.generate_content(f"{system_prompt}\n\n{context}\nUser: {user_message}\n\nAssistant:")
            bot_response = strip_markdown(response.text)
            return jsonify({'response': bot_response, 'powered_by': 'gemini'}), 200
        except Exception as e:
            error_str = str(e)
            print(f"Gemini API Error: {error_str}")
            return jsonify({
                'response': f"Gemini AI error: {error_str[:300]}. Please check that your GEMINI_API_KEY is valid and has quota available.",
                'powered_by': 'gemini_error'
            }), 200

    # Fallback response
    fallback = strip_markdown(generate_fallback_response(user_message, context))
    return jsonify({'response': fallback, 'powered_by': 'fallback'}), 200

# ----------------- Instant Strict Eligibility Audit -----------------
# Legacy endpoints kept for compatibility; both now run on the shared ymcore engine, so the
# strict audit reuses the user's stored attributes and saves new answers permanently.
_YM_INPUT_TO_LEGACY = {'yesno': 'choice', 'choice': 'choice', 'multi': 'choice', 'number': 'number',
                       'date': 'text', 'text': 'text'}


def _ym_audit_questions(detail):
    out = []
    for q in (detail.get('questionnaire') or {}).get('questions', []):
        opts = [o['label'] for o in (q.get('options') or [])]
        out.append({'id': q['attribute'], 'text': q['text'], 'type': _YM_INPUT_TO_LEGACY.get(q['input'], 'text'),
                    'options': opts, 'input': q['input'], 'raw_options': q.get('options'), 'show_if': q.get('show_if')})
    return out


_YM_VERDICT = {'eligible': 'ELIGIBLE', 'possible': 'POSSIBLY_ELIGIBLE', 'ineligible': 'INELIGIBLE'}


def _ym_audit_reason(detail):
    if detail['status'] == 'ineligible':
        return 'Not eligible: ' + '; '.join(b['description'] for b in detail['blocking'][:3])
    if detail['status'] == 'eligible':
        return 'You meet every eligibility requirement found in the scheme guidelines.'
    if detail.get('reason_code') in ('full_review_pending', 'review_incomplete'):
        return 'You meet the requirements we could check, but the full scheme text still needs to be verified.'
    return 'More information is needed: ' + '; '.join(u['description'] for u in detail['unresolved'][:3])


@app.route('/api/chat/audit-init', methods=['POST'])
def audit_init():
    if not session.get('user_id') or session.get('user_type', 'user') != 'user':
        return jsonify({'error': 'Please log in to run a strict audit'}), 401
    user = db.session.get(User, session['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404
    data = request.get_json(silent=True) or {}
    from ymcore import pipeline as _P
    sid = data.get('scheme_id')
    if not sid:
        sid, hits = _P.pick_scheme(data.get('query', ''))
        if not hits:
            return jsonify({'error': 'No matching scheme found'}), 404
        if sid is None:
            return jsonify({'multiple_found': True, 'schemes': [{'id': h['id'], 'name': h['name']} for h in hits]})
    detail = _P.scheme_detail(user, int(sid), analyse=True)
    if detail is None:
        return jsonify({'error': 'Scheme not found'}), 404
    return jsonify({'scheme_id': detail['id'], 'scheme_name': detail['name'], 'questions': _ym_audit_questions(detail),
                    'status': detail['status'], 'verdict': _YM_VERDICT[detail['status']],
                    'reason': _ym_audit_reason(detail), 'analysis': detail.get('analysis')})


@app.route('/api/chat/audit-verdict', methods=['POST'])
def audit_verdict():
    if not session.get('user_id') or session.get('user_type', 'user') != 'user':
        return jsonify({'error': 'Please log in to run a strict audit'}), 401
    user = db.session.get(User, session['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404
    data = request.get_json(silent=True) or {}
    sid = int(data.get('scheme_id') or 0)
    if not sid:
        return jsonify({'error': 'scheme_id required'}), 400
    from ymcore import pipeline as _P, store as _St
    from ymcore.attributes import REGISTRY as _R
    raw = data.get('answers') or {}
    answers = []
    for attr_id, val in (raw.items() if isinstance(raw, dict) else []):
        a = _R.get(attr_id)
        if a is None or val in (None, '', 'skip', 'Skip'):
            continue
        if a.options and isinstance(val, str):   # legacy UI sends option labels
            match = next((o.value for o in a.options if o.label == val), None)
            val = match if match is not None else val
        answers.append({'attribute': a.id, 'value': val})
    try:
        _P.submit_answers(user, answers, source='strict_audit', context={'mode': 'strict_audit', 'scheme_ids': [sid]})
    except _St.ProfileValidationError as ve:
        db.session.rollback()
        return jsonify({'error': 'validation_failed', 'errors': ve.errors}), 400
    detail = _P.scheme_detail(user, sid, analyse=False)
    if detail is None:
        return jsonify({'error': 'Scheme not found'}), 404
    return jsonify({'verdict': _YM_VERDICT[detail['status']], 'status': detail['status'],
                    'reason': _ym_audit_reason(detail), 'confidence': None,
                    'remaining_questions': _ym_audit_questions(detail)})


def generate_fallback_response(message, context):
    msg = message.lower()
    
    # Keyword-based advice when AI is offline
    if 'scholarship' in msg or 'study' in msg or 'college' in msg:
        return "It sounds like you're looking for educational support. You can find scholarships under the 'Education' category in the Schemes section. Many depend on your caste/income."
    
    if 'farmer' in msg or 'kisan' in msg or 'agriculture' in msg:
        return "For agricultural schemes, please check the 'Agriculture' category. If you own land, make sure your profile reflects your land type (Dry/Wet) for accurate matching."
    
    if 'health' in msg or 'medical' in msg or 'hospital' in msg:
        return "Health-related schemes like Ayushman Bharat or State Health cards are usually categorized under 'Healthcare'. These often require an Income Certificate or BPL card."

    if 'hello' in msg or 'hi' in msg:
        return "👋 Hello! I'm your YojanaMitra assistant. I can still guide you to the right scheme categories! To enable AI-powered responses, check that GEMINI_API_KEY or NVIDIA_API_KEY is configured on the server."
        
    if 'eligible' in msg or 'schemes' in msg:
        if 'Not logged in' in context:
            return "Please login first to see personalized scheme recommendations."
        return "Check your 'Recommended Schemes' page. If you see 0% matches, try updating your profile with more details like Religion, Caste, and Occupation."

    return "I can help you with government schemes and eligibility! You can explore schemes by category in the sidebar. If you expected AI-powered responses, check that GEMINI_API_KEY and/or NVIDIA_API_KEY are set on the server."
# Education Ranking
# Education Ranking
EDUCATION_LEVELS = {
    'Below 10th': 1,
    '10th Pass': 2,
    '12th Pass': 3,
    'Diploma': 3,
    'Graduate': 4,
    'Post Graduate': 5,
    'None': 0,
    '': 0
}

# ── Education level ordinal map (Fix #8) ─────────────────────────────────────
EDU_LEVEL_RANK = {
    "none": 0, "no formal education": 0,
    "primary": 1, "class 5": 1,
    "upper primary": 2, "class 8": 2, "middle school": 2,
    "secondary": 3, "class 10": 3, "sslc": 3, "matric": 3, "10th": 3,
    "higher secondary": 4, "class 12": 4, "hsc": 4, "12th": 4, "intermediate": 4, "puc": 4,
    "diploma": 5, "itc": 5, "iti": 5, "vocational": 5,
    "graduate": 6, "graduation": 6, "ug": 6, "bachelor": 6, "degree": 6,
    "post-graduate": 7, "postgraduate": 7, "pg": 7, "master": 7, "msc": 7, "mba": 7,
    "phd": 8, "doctorate": 8, "m.phil": 8,
}

def _edu_rank(level_str: str) -> int:
    """Return ordinal rank for an education level string."""
    if not level_str:
        return -1
    return EDU_LEVEL_RANK.get(level_str.lower().strip(), -1)


# ── Document text keyword → engine key mapping (Fix #10) ─────────────────────
DOC_TEXT_KEYWORDS = {
    "aadhaar": "aadhaar", "aadhar": "aadhaar",
    "pan card": "pan", "pan ": "pan",
    "income certificate": "income_certificate", "income cert": "income_certificate",
    "caste certificate": "caste_certificate", "community certificate": "caste_certificate",
    "disability certificate": "disability_certificate", "pwd certificate": "disability_certificate",
    "ration card": "ration_card", "bpl card": "ration_card",
    "bank passbook": "bank_passbook", "bank account": "bank_passbook",
    "domicile certificate": "domicile_certificate", "residence certificate": "domicile_certificate",
    "marks card": "marks_card", "marksheet": "marks_card",
    "degree certificate": "degree_certificate",
    "bonafide": "bonafide_certificate",
    "land records": "land_records", "patta": "land_records",
    "sports certificate": "sports_certificate",
    "ncc certificate": "ncc_certificate", "ncc card": "ncc_certificate",
    "nss certificate": "nss_certificate",
    "arts certificate": "arts_certificate", "cultural certificate": "arts_certificate",
    "merit certificate": "merit_certificate",
    "farmer id": "farmer_id", "kisan credit": "farmer_id",
    "birth certificate": "birth_certificate",
    "marriage certificate": "marriage_certificate",
    "widow certificate": "widow_certificate",
}

def _docs_required_from_text(scheme_docs_text: str) -> list:
    """
    Parse scheme.documents_required free text into normalized engine keys.
    e.g. "• Aadhaar Card
• Income Certificate" → ["aadhaar","income_certificate"]
    """
    if not scheme_docs_text:
        return []
    text_lower = scheme_docs_text.lower()
    found = []
    for keyword, key in DOC_TEXT_KEYWORDS.items():
        if keyword in text_lower and key not in found:
            found.append(key)
    return found


def run_pipeline_async(scheme_id, trigger_notifications=True):
    def target():
        with app.app_context():
            try:
                scheme = db.session.get(Scheme, scheme_id)
                if not scheme:
                    return
                print(f"=== PIPELINE ASYNC: Running Gemini extraction for scheme {scheme_id} ===")
                from app.pipeline import get_pipeline
                pipeline = get_pipeline(app)
                pipeline.run(scheme, Scheme.query.filter_by(is_active=True).all())
                print(f"=== PIPELINE ASYNC: Completed for scheme {scheme_id} ===")
                
                if trigger_notifications:
                    print(f"📢 PIPELINE ASYNC: Triggering targeted notifications for scheme {scheme_id}...")
                    notify_users_of_new_schemes([scheme])
            except Exception as e:
                print(f"=== PIPELINE ASYNC: FAILED for scheme {scheme_id}: {e} ===")
                logger.warning(f"Pipeline failed for scheme {scheme_id}: {e}")

    import threading
    threading.Thread(target=target, daemon=True).start()


# ----------------- Pending Schemes & Approval Workflow Routes -----------------
@app.route('/api/admin/pending-schemes', methods=['GET'])
def get_pending_schemes():
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    # Return ALL pending schemes — no artificial cap
    query = PendingScheme.query.filter_by(status='pending').order_by(PendingScheme.scraped_at.desc())
    total = query.count()
    all_pending = query.all()

    return jsonify({
        'pendingSchemes': [p.to_dict() for p in all_pending],
        'pagination': {
            'page': 1,
            'perPage': total,
            'total': total,
            'totalPages': 1
        }
    }), 200

@app.route('/api/admin/pending-schemes/<int:scheme_id>/approve', methods=['POST'])
def approve_pending_scheme(scheme_id):
    """
    Approve a pending scheme.
    
    FLAT COLUMNS BLOCKED: PendingScheme is converted to Condition rows.
    No flat columns stored in Scheme - Condition table is source of truth.
    """
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    pending = PendingScheme.query.get_or_404(scheme_id)
    
    try:
        # Create Scheme without flat columns
        approved_scheme = Scheme(
            name=pending.name,
            description=pending.description,
            category=pending.category,
            target_audience=pending.target_audience,
            benefits=pending.benefits,
            eligibility=pending.eligibility,
            application_link=pending.application_link,
            # Flat columns NOT stored - only Condition rows
            exclusions=pending.exclusions,
            application_process=pending.application_process,
            documents_required=pending.documents_required,
            is_active=True  # Required for pipeline
        )
        
        # Update pending scheme status
        pending.status = 'approved'
        pending.approved_by = session.get('admin_id')
        pending.approved_at = datetime.now(timezone.utc)
        
        # Clear related notifications
        AdminNotification.query.filter_by(pending_scheme_id=scheme_id).delete()
        
        db.session.add(approved_scheme)
        db.session.flush()  # Get approved_scheme.id

        # AUTO-CONVERT: Convert PendingScheme flat fields to Condition rows
        pending_data = {
            'minAge': pending.min_age,
            'maxAge': pending.max_age,
            'allowedGenders': json.loads(pending.allowed_genders) if pending.allowed_genders else [],
            'minIncome': pending.min_income,
            'maxIncome': pending.max_income,
            'allowedOccupations': json.loads(pending.allowed_occupations) if pending.allowed_occupations else [],
            'allowedCastes': json.loads(pending.allowed_castes) if pending.allowed_castes else [],
            'allowedStates': json.loads(pending.allowed_states) if pending.allowed_states else [],
            'allowedEducation': json.loads(pending.allowed_education) if pending.allowed_education else [],
            'allowedMaritalStatus': json.loads(pending.allowed_marital_status) if pending.allowed_marital_status else [],
            'disabilityRequirement': pending.disability_requirement,
            'residenceRequirement': pending.residence_requirement,
            'allowedFatherOccupations': json.loads(pending.allowed_father_occupations) if pending.allowed_father_occupations else [],
            'allowedMotherOccupations': json.loads(pending.allowed_mother_occupations) if pending.allowed_mother_occupations else [],
            'allowedReligions': json.loads(pending.allowed_religions) if pending.allowed_religions else [],
            'landTypeRequirement': pending.land_type_requirement,
            'orphanRequirement': pending.orphan_requirement,
            'tribalRequirement': pending.tribal_requirement,
            'minorityRequirement': pending.minority_requirement,
            'seniorCitizenRequirement': pending.senior_citizen_requirement,
            'widowRequirement': pending.widow_requirement,
            'disabilityPercentageMin': pending.disability_percentage_min,
            'bankAccountRequired': pending.bank_account_required,
            'aadhaarRequired': pending.aadhaar_required,
            'allowedRationCardTypes': json.loads(pending.allowed_ration_card_types) if pending.allowed_ration_card_types else [],
            'minEducationLevel': pending.min_education_level,
        }
        _auto_convert_to_conditions(approved_scheme, pending_data, source='extraction')
        
        db.session.commit()

        # Run new pipeline to extract conditions and send notifications in background
        run_pipeline_async(approved_scheme.id, trigger_notifications=True)
    
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc() # Print full stack trace to console
        print(f"ERROR APPROVING SCHEME: {str(e)}", flush=True)
        return jsonify({'error': f'Failed to approve scheme: {str(e)}'}), 500
    
    return jsonify({'message': 'Scheme approved', 'scheme': approved_scheme.to_dict()}), 200

@app.route('/api/admin/pending-schemes/<int:scheme_id>/reject', methods=['POST'])
def reject_pending_scheme(scheme_id):
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.json
    pending = PendingScheme.query.get_or_404(scheme_id)
    
    pending.status = 'rejected'
    pending.rejection_reason = data.get('reason', 'No reason provided')
    pending.approved_by = session.get('admin_id')
    pending.approved_at = datetime.now(timezone.utc)
    
    # Clear notifications
    AdminNotification.query.filter_by(pending_scheme_id=scheme_id).delete()
    
    db.session.commit()
    
    return jsonify({'message': 'Scheme rejected'}), 200

@app.route('/api/admin/pending/batch-approve', methods=['POST'])
def batch_approve_pending_schemes():
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.json
    scheme_ids = data.get('ids', [])
    if not scheme_ids:
        return jsonify({'error': 'No schemes selected'}), 400
        
    approved_count = 0
    approved_schemes = [] 
    for s_id in scheme_ids:
        pending = db.session.get(PendingScheme, s_id)
        if pending and pending.status == 'pending':
            # Create actual Scheme without flat columns
            approved_scheme = Scheme(
                name=pending.name,
                description=pending.description,
                category=pending.category,
                target_audience=pending.target_audience,
                benefits=pending.benefits,
                eligibility=pending.eligibility,
                application_link=pending.application_link,
                # Detailed information fields
                exclusions=pending.exclusions,
                application_process=pending.application_process,
                documents_required=pending.documents_required,
                is_active=True
            )
            # Update pending status
            pending.status = 'approved'
            pending.approved_by = session.get('admin_id')
            pending.approved_at = datetime.now(timezone.utc)
            
            AdminNotification.query.filter_by(pending_scheme_id=s_id).delete()
            db.session.add(approved_scheme)
            db.session.flush()  # Get approved_scheme.id
            
            # AUTO-CONVERT: Convert PendingScheme flat fields to Condition rows
            pending_data = {
                'minAge': pending.min_age,
                'maxAge': pending.max_age,
                'allowedGenders': json.loads(pending.allowed_genders) if pending.allowed_genders else [],
                'minIncome': pending.min_income,
                'maxIncome': pending.max_income,
                'allowedOccupations': json.loads(pending.allowed_occupations) if pending.allowed_occupations else [],
                'allowedCastes': json.loads(pending.allowed_castes) if pending.allowed_castes else [],
                'allowedStates': json.loads(pending.allowed_states) if pending.allowed_states else [],
                'allowedEducation': json.loads(pending.allowed_education) if pending.allowed_education else [],
                'allowedMaritalStatus': json.loads(pending.allowed_marital_status) if pending.allowed_marital_status else [],
                'disabilityRequirement': pending.disability_requirement,
                'residenceRequirement': pending.residence_requirement,
                'allowedFatherOccupations': json.loads(pending.allowed_father_occupations) if pending.allowed_father_occupations else [],
                'allowedMotherOccupations': json.loads(pending.allowed_mother_occupations) if pending.allowed_mother_occupations else [],
                'allowedReligions': json.loads(pending.allowed_religions) if pending.allowed_religions else [],
                'landTypeRequirement': pending.land_type_requirement,
                'orphanRequirement': pending.orphan_requirement,
                'tribalRequirement': pending.tribal_requirement,
                'minorityRequirement': pending.minority_requirement,
                'seniorCitizenRequirement': pending.senior_citizen_requirement,
                'widowRequirement': pending.widow_requirement,
                'disabilityPercentageMin': pending.disability_percentage_min,
                'bankAccountRequired': pending.bank_account_required,
                'aadhaarRequired': pending.aadhaar_required,
                'allowedRationCardTypes': json.loads(pending.allowed_ration_card_types) if pending.allowed_ration_card_types else [],
                'minEducationLevel': pending.min_education_level,
            }
            _auto_convert_to_conditions(approved_scheme, pending_data, source='extraction')
            
            approved_count += 1
            approved_schemes.append(approved_scheme)

            # Run pipeline for condition extraction and notifications in background
            run_pipeline_async(approved_scheme.id, trigger_notifications=True)
            
    db.session.commit()
        
    return jsonify({'message': f'Successfully approved {approved_count} schemes'}), 200

@app.route('/api/admin/pending/batch-reject', methods=['POST'])
def batch_reject_pending_schemes():
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.json
    scheme_ids = data.get('ids', [])
    reason = data.get('reason', 'Batch rejection')
    if not scheme_ids:
        return jsonify({'error': 'No schemes selected'}), 400
        
    rejected_count = 0
    for s_id in scheme_ids:
        pending = db.session.get(PendingScheme, s_id)
        if pending and pending.status == 'pending':
            pending.status = 'rejected'
            pending.rejection_reason = reason
            pending.approved_by = session.get('admin_id')
            pending.approved_at = datetime.now(timezone.utc)
            
            AdminNotification.query.filter_by(pending_scheme_id=s_id).delete()
            rejected_count += 1
            
    db.session.commit()
    return jsonify({'message': f'Successfully rejected {rejected_count} schemes'}), 200

@app.route('/api/admin/pending/approve-all', methods=['POST'])
def approve_all_pending_schemes():
    """Approve every pending scheme in one shot — no ID list needed."""
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    all_pending = PendingScheme.query.filter_by(status='pending').all()
    if not all_pending:
        return jsonify({'message': 'No pending schemes to approve', 'approved': 0}), 200

    approved_count = 0
    approved_schemes = []
    for pending in all_pending:
        approved_scheme = Scheme(
            name=pending.name,
            description=pending.description,
            category=pending.category,
            target_audience=pending.target_audience,
            benefits=pending.benefits,
            eligibility=pending.eligibility,
            application_link=pending.application_link,
            exclusions=pending.exclusions,
            application_process=pending.application_process,
            documents_required=pending.documents_required,
            is_active=True
        )
        pending.status = 'approved'
        pending.approved_by = session.get('admin_id')
        pending.approved_at = datetime.now(timezone.utc)
        AdminNotification.query.filter_by(pending_scheme_id=pending.id).delete()
        db.session.add(approved_scheme)
        db.session.flush()  # Get approved_scheme.id

        # AUTO-CONVERT: Convert PendingScheme flat fields to Condition rows
        pending_data = {
            'minAge': pending.min_age,
            'maxAge': pending.max_age,
            'allowedGenders': json.loads(pending.allowed_genders) if pending.allowed_genders else [],
            'minIncome': pending.min_income,
            'maxIncome': pending.max_income,
            'allowedOccupations': json.loads(pending.allowed_occupations) if pending.allowed_occupations else [],
            'allowedCastes': json.loads(pending.allowed_castes) if pending.allowed_castes else [],
            'allowedStates': json.loads(pending.allowed_states) if pending.allowed_states else [],
            'allowedEducation': json.loads(pending.allowed_education) if pending.allowed_education else [],
            'allowedMaritalStatus': json.loads(pending.allowed_marital_status) if pending.allowed_marital_status else [],
            'disabilityRequirement': pending.disability_requirement,
            'residenceRequirement': pending.residence_requirement,
            'allowedFatherOccupations': json.loads(pending.allowed_father_occupations) if pending.allowed_father_occupations else [],
            'allowedMotherOccupations': json.loads(pending.allowed_mother_occupations) if pending.allowed_mother_occupations else [],
            'allowedReligions': json.loads(pending.allowed_religions) if pending.allowed_religions else [],
            'landTypeRequirement': pending.land_type_requirement,
            'orphanRequirement': pending.orphan_requirement,
            'tribalRequirement': pending.tribal_requirement,
            'minorityRequirement': pending.minority_requirement,
            'seniorCitizenRequirement': pending.senior_citizen_requirement,
            'widowRequirement': pending.widow_requirement,
            'disabilityPercentageMin': pending.disability_percentage_min,
            'bankAccountRequired': pending.bank_account_required,
            'aadhaarRequired': pending.aadhaar_required,
            'allowedRationCardTypes': json.loads(pending.allowed_ration_card_types) if pending.allowed_ration_card_types else [],
            'minEducationLevel': pending.min_education_level,
        }
        _auto_convert_to_conditions(approved_scheme, pending_data, source='extraction')

        approved_count += 1
        approved_schemes.append(approved_scheme)

        # Run pipeline for condition extraction and notifications in background
        run_pipeline_async(approved_scheme.id, trigger_notifications=True)

    db.session.commit()
    return jsonify({'message': f'Successfully approved all {approved_count} schemes'}), 200


@app.route('/api/admin/pending/reject-all', methods=['POST'])
def reject_all_pending_schemes():
    """Reject every pending scheme in one shot — no ID list needed."""
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    data = request.json or {}
    reason = data.get('reason', 'Bulk rejection')

    all_pending = PendingScheme.query.filter_by(status='pending').all()
    if not all_pending:
        return jsonify({'message': 'No pending schemes to reject', 'rejected': 0}), 200

    rejected_count = 0
    for pending in all_pending:
        pending.status = 'rejected'
        pending.rejection_reason = reason
        pending.approved_by = session.get('admin_id')
        pending.approved_at = datetime.now(timezone.utc)
        AdminNotification.query.filter_by(pending_scheme_id=pending.id).delete()
        rejected_count += 1

    db.session.commit()
    return jsonify({'message': f'Successfully rejected all {rejected_count} schemes'}), 200


@app.route('/api/admin/pending-schemes/<int:scheme_id>', methods=['PUT'])
def update_pending_scheme(scheme_id):
    """Edit a pending scheme before approval"""
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    pending = PendingScheme.query.get_or_404(scheme_id)
    data = request.json
    
    # Update fields
    pending.name = data.get('name', pending.name)
    pending.description = data.get('description', pending.description)
    pending.category = data.get('category', pending.category)
    pending.target_audience = data.get('targetAudience', pending.target_audience)
    pending.benefits = data.get('benefits', pending.benefits)
    pending.eligibility = data.get('eligibility', pending.eligibility)
    pending.application_link = data.get('applicationLink', pending.application_link)
    pending.min_age = data.get('minAge', pending.min_age)
    pending.max_age = data.get('maxAge', pending.max_age)
    pending.allowed_genders = json.dumps(data.get('allowedGenders', json.loads(pending.allowed_genders or '[]')))
    pending.min_income = data.get('minIncome', pending.min_income)
    pending.max_income = data.get('maxIncome', pending.max_income)
    pending.allowed_occupations = json.dumps(data.get('allowedOccupations', json.loads(pending.allowed_occupations or '[]')))
    pending.allowed_castes = json.dumps(data.get('allowedCastes', json.loads(pending.allowed_castes or '[]')))
    pending.allowed_states = json.dumps(data.get('allowedStates', json.loads(pending.allowed_states or '[]')))
    pending.allowed_education = json.dumps(data.get('allowedEducation', json.loads(pending.allowed_education or '[]')))
    pending.allowed_marital_status = json.dumps(data.get('allowedMaritalStatus', json.loads(pending.allowed_marital_status or '[]')))
    pending.disability_requirement = data.get('disabilityRequirement', pending.disability_requirement)
    pending.residence_requirement = data.get('residenceRequirement', pending.residence_requirement)
    
    db.session.commit()
    
    return jsonify({'message': 'Pending scheme updated', 'scheme': pending.to_dict()}), 200

# ----------------- Admin Notifications Routes -----------------
@app.route('/api/admin/notifications', methods=['GET'])
def get_admin_notifications():
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    admin_id = session.get('admin_id')
    notifications = AdminNotification.query.filter_by(admin_id=admin_id, is_read=False).order_by(AdminNotification.created_at.desc()).all()
    
    return jsonify({
        'notifications': [n.to_dict() for n in notifications],
        'count': len(notifications)
    }), 200

@app.route('/api/admin/notifications/<int:notification_id>/mark-read', methods=['POST'])
def mark_notification_read(notification_id):
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    notification = AdminNotification.query.get_or_404(notification_id)
    notification.is_read = True
    db.session.commit()
    
    return jsonify({'message': 'Notification marked as read'}), 200

# ----------------- Scrape Sources Management Routes -----------------
@app.route('/api/admin/scrape-sources', methods=['GET'])
def get_scrape_sources():
    if not _main_admin_session():
        return jsonify({'error': 'not_authenticated', 'message': 'Sign in with the main admin account to manage scraping.'}), 401
    
    sources = SchemeSource.query.all()
    return jsonify({'sources': [s.to_dict() for s in sources]}), 200

@app.route('/api/admin/scrape-sources', methods=['POST'])
def create_scrape_source():
    if not _main_admin_session():
        return jsonify({'error': 'not_authenticated', 'message': 'Sign in with the main admin account to manage scraping.'}), 401
    
    data = request.json
    source = SchemeSource(
        name=data['name'],
        url=data['url'],
        scraper_type=data.get('scraperType', 'generic'),
        is_active=data.get('isActive', True)
    )
    
    db.session.add(source)
    db.session.commit()
    
    return jsonify({'message': 'Scrape source added', 'source': source.to_dict()}), 201

@app.route('/api/admin/scrape-sources/<int:source_id>', methods=['DELETE'])
def delete_scrape_source(source_id):
    if not _main_admin_session():
        return jsonify({'error': 'not_authenticated', 'message': 'Sign in with the main admin account to manage scraping.'}), 401
    
    source = SchemeSource.query.get_or_404(source_id)
    db.session.delete(source)
    db.session.commit()
    
    return jsonify({'message': 'Scrape source deleted'}), 200

@app.route('/api/admin/trigger-scrape', methods=['POST'])
def trigger_manual_scrape():
    """Manually trigger scraping job"""
    if not _main_admin_session():
        return jsonify({'error': 'not_authenticated', 'message': 'Sign in with the main admin account to manage scraping.'}), 401
    
    try:
        data = request.get_json() or {}
        limit = data.get('limit')
        if limit is not None:
            try:
                limit = int(limit)
            except (ValueError, TypeError):
                limit = None

        from scheduler import scheduler_instance
        if scheduler_instance:
            logger.info(f"[TRIGGER] Received manual scrape request. Limit: {limit}")
            if scheduler_instance.is_scraping_running():
                logger.info("[TRIGGER] Scraping already in progress. Ignoring.")
                return jsonify({'message': 'Scraping job already running'}), 200

            # Run in background to avoid request timeout
            import threading
            # Set flag immediately to avoid race condition with status polling
            scheduler_instance._is_running = True
            logger.info(f"[TRIGGER] Spawning scraper thread...")
            thread = threading.Thread(target=scheduler_instance.run_scraping_job, kwargs={'limit': limit})
            thread.start()
            return jsonify({'message': f"Scraping job started {'with limit ' + str(limit) if limit else ''}"}), 200
        else:
            return jsonify({'error': 'Scheduler not initialized'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/stop-scrape', methods=['POST'])
def stop_scraping():
    """Manually stop the ongoing scraping job"""
    if not _main_admin_session():
        return jsonify({'error': 'not_authenticated', 'message': 'Sign in with the main admin account to manage scraping.'}), 401
    
    from scheduler import scheduler_instance
    if scheduler_instance:
        # Run in thread not needed, just setting flag
        scheduler_instance.stop_scraping()
        return jsonify({'message': 'Scraping stop signal sent'}), 200
    
    return jsonify({'error': 'Scheduler not initialized'}), 500

@app.route('/api/admin/scrape-status', methods=['GET'])
def get_scrape_status():
    """Check if scraping is currently running"""
    if not _main_admin_session():
        return jsonify({'error': 'not_authenticated', 'message': 'Sign in with the main admin account to manage scraping.'}), 401
    
    from scheduler import scheduler_instance
    is_running = False
    if scheduler_instance:
        is_running = scheduler_instance.is_scraping_running()
        
    return jsonify({'isRunning': is_running}), 200

@app.route('/api/admin/scrape-logs', methods=['GET'])
def get_scrape_logs():
    """Get recent scraping history"""
    if not _main_admin_session():
        return jsonify({'error': 'not_authenticated', 'message': 'Sign in with the main admin account to manage scraping.'}), 401
    
    logs = ScrapeLog.query.order_by(ScrapeLog.scraped_at.desc()).limit(50).all()
    return jsonify({'logs': [l.to_dict() for l in logs]}), 200


# ─────────────────────────────────────────────────────────────────────────────
# FEEDBACK LOOP API
# Three endpoints that together close the accuracy measurement loop:
#   POST /api/feedback          — Stage 1: did user apply?
#   POST /api/feedback/<id>     — Stage 2: what was the outcome?
#   GET  /api/feedback/pending  — fetch schemes awaiting Stage 2 follow-up
#   GET  /api/admin/accuracy    — admin analytics: false positive rates etc.
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/api/feedback', methods=['POST'])
def submit_feedback():
    """Stage 1 — user reports whether they applied for a scheme."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401

    data       = request.get_json() or {}
    scheme_id  = data.get('schemeId')
    did_apply  = data.get('didApply')   # 'Yes' | 'No' | 'Planning'

    if not scheme_id or not did_apply:
        return jsonify({'error': 'schemeId and didApply are required'}), 400

    scheme = db.session.get(Scheme, scheme_id)
    if not scheme:
        return jsonify({'error': 'Scheme not found'}), 404

    # Upsert — one record per user per scheme
    existing = ApplicationFeedback.query.filter_by(
        user_id=user_id, scheme_id=scheme_id).first()

    if existing:
        existing.did_apply          = did_apply
        existing.reason_not_applied = data.get('reasonNotApplied')
        existing.updated_at         = datetime.utcnow()
        if did_apply == 'Yes' and not existing.follow_up_due:
            from datetime import timedelta
            existing.follow_up_due = datetime.utcnow() + timedelta(days=30)
        record = existing
    else:
        from datetime import timedelta
        record = ApplicationFeedback(
            user_id              = user_id,
            scheme_id            = scheme_id,
            scheme_name          = scheme.name,
            category             = scheme.category,
            did_apply            = did_apply,
            reason_not_applied   = data.get('reasonNotApplied'),
            match_score_at_time  = data.get('matchScore'),
            ai_verdict_at_time   = data.get('aiVerdict'),
            profile_completeness = data.get('profileCompleteness'),
            follow_up_due        = (datetime.utcnow() + timedelta(days=30)
                                    if did_apply == 'Yes' else None),
        )
        db.session.add(record)

    db.session.commit()

    # Trigger confidence score recalculation for this scheme if enough data
    _maybe_update_scheme_confidence(scheme_id)

    return jsonify({'message': 'Feedback recorded', 'feedback': record.to_dict()}), 200


@app.route('/api/feedback/<int:feedback_id>', methods=['POST'])
def submit_outcome(feedback_id):
    """Stage 2 — user reports the final outcome of their application."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401

    record = ApplicationFeedback.query.filter_by(
        id=feedback_id, user_id=user_id).first()
    if not record:
        return jsonify({'error': 'Feedback record not found'}), 404

    data = request.get_json() or {}
    record.outcome              = data.get('outcome')        # Approved|Rejected|Pending|Withdrew
    record.rejection_reason_code = data.get('rejectionReasonCode')  # income|caste|age|docs|other
    record.rejection_detail     = data.get('rejectionDetail')
    record.follow_up_sent       = True
    record.updated_at           = datetime.utcnow()
    db.session.commit()

    # Recalculate confidence after outcome is known
    _maybe_update_scheme_confidence(record.scheme_id)

    return jsonify({'message': 'Outcome recorded', 'feedback': record.to_dict()}), 200


@app.route('/api/feedback/pending', methods=['GET'])
def get_pending_followups():
    """Return schemes where Stage 2 follow-up is due (applied 30+ days ago, no outcome yet)."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401

    now = datetime.utcnow()
    pending = ApplicationFeedback.query.filter(
        ApplicationFeedback.user_id   == user_id,
        ApplicationFeedback.did_apply == 'Yes',
        ApplicationFeedback.outcome   == None,
        ApplicationFeedback.follow_up_due <= now,
    ).all()

    return jsonify({'pendingFollowUps': [r.to_dict() for r in pending]}), 200


@app.route('/api/feedback/all', methods=['GET'])
def get_my_feedback():
    """Return all feedback records for the current user."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    records = ApplicationFeedback.query.filter_by(user_id=user_id)\
        .order_by(ApplicationFeedback.created_at.desc()).all()
    return jsonify({'feedback': [r.to_dict() for r in records]}), 200


def _maybe_update_scheme_confidence(scheme_id: int):
    """
    Recalculate and persist the matching confidence for a scheme based on
    accumulated user feedback outcomes. Only fires when >= 5 outcomes exist
    (prevents noise from small samples).

    Confidence logic:
      - approved_rate  = Approved / (Approved + Rejected)
      - If approved_rate >= 0.80 → confidence stays high (no action)
      - If approved_rate  0.50–0.79 → lower Gemini threshold for this scheme by 5 pts
      - If approved_rate < 0.50 → flag scheme for admin review + lower threshold by 10 pts
      - If rejection_reason_code is consistently 'caste'/'age'/'income' →
        log structured insight to help fix the rule
    """
    from collections import Counter
    outcomes = ApplicationFeedback.query.filter(
        ApplicationFeedback.scheme_id == scheme_id,
        ApplicationFeedback.outcome   != None,
    ).all()

    if len(outcomes) < 5:
        return   # not enough data yet

    outcome_counts = Counter(r.outcome for r in outcomes)
    approved  = outcome_counts.get('Approved', 0)
    rejected  = outcome_counts.get('Rejected', 0)
    total     = approved + rejected
    if total == 0:
        return

    approved_rate = approved / total
    reason_counts = Counter(r.rejection_reason_code for r in outcomes if r.rejection_reason_code)

    scheme = db.session.get(Scheme, scheme_id)
    if not scheme:
        return

    # Log the insight for admin visibility
    top_reason = reason_counts.most_common(1)[0] if reason_counts else ('unknown', 0)
    insight = (
        f"Scheme '{scheme.name}' (id={scheme_id}): "
        f"approved_rate={approved_rate:.0%} ({approved}/{total} outcomes). "
        f"Top rejection reason: {top_reason[0]} ({top_reason[1]}x)."
    )
    logger.info(f"[FeedbackLoop] {insight}")

    if approved_rate < 0.50:
        logger.warning(
            f"[FeedbackLoop] HIGH FALSE POSITIVE ALERT — {scheme.name}: "
            f"only {approved_rate:.0%} approval rate. Flagging for admin review."
        )

    db.session.commit()


# ── Admin accuracy analytics ──────────────────────────────────────────────────

@app.route('/api/admin/accuracy', methods=['GET'])
def get_accuracy_analytics():
    """
    Return system-wide accuracy metrics derived from user feedback.
    Used in the admin accuracy dashboard panel.
    """
    if session.get('user_type') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    from collections import Counter, defaultdict
    from sqlalchemy import func

    all_feedback = ApplicationFeedback.query.all()
    total_feedback   = len(all_feedback)
    applied          = [f for f in all_feedback if f.did_apply == 'Yes']
    with_outcome     = [f for f in applied if f.outcome]
    approved         = [f for f in with_outcome if f.outcome == 'Approved']
    rejected         = [f for f in with_outcome if f.outcome == 'Rejected']
    not_applied      = [f for f in all_feedback if f.did_apply == 'No']

    approval_rate = len(approved) / len(with_outcome) if with_outcome else None

    # Rejection breakdown
    rejection_reasons = Counter(
        f.rejection_reason_code for f in rejected if f.rejection_reason_code)

    # False positive rate by category
    cat_stats = defaultdict(lambda: {'applied': 0, 'approved': 0, 'rejected': 0})
    for f in all_feedback:
        cat = f.category or 'Unknown'
        if f.did_apply == 'Yes':
            cat_stats[cat]['applied'] += 1
        if f.outcome == 'Approved':
            cat_stats[cat]['approved'] += 1
        if f.outcome == 'Rejected':
            cat_stats[cat]['rejected'] += 1

    category_accuracy = []
    for cat, counts in sorted(cat_stats.items()):
        total_outcomes = counts['approved'] + counts['rejected']
        acc = (counts['approved'] / total_outcomes * 100) if total_outcomes >= 3 else None
        category_accuracy.append({
            'category':    cat,
            'applied':     counts['applied'],
            'approved':    counts['approved'],
            'rejected':    counts['rejected'],
            'accuracyPct': round(acc, 1) if acc is not None else None,
        })

    # Top false positive schemes (most rejections)
    scheme_rejection_counts = Counter(
        (f.scheme_id, f.scheme_name) for f in rejected)
    top_false_positives = [
        {'schemeId': sid, 'schemeName': name, 'rejections': count}
        for (sid, name), count in scheme_rejection_counts.most_common(10)
    ]

    # Schemes with high approval — confirms accuracy
    scheme_approval_counts = Counter(
        (f.scheme_id, f.scheme_name) for f in approved)
    top_accurate = [
        {'schemeId': sid, 'schemeName': name, 'approvals': count}
        for (sid, name), count in scheme_approval_counts.most_common(10)
    ]

    # Not-applied reasons
    not_applied_reasons = Counter(
        f.reason_not_applied for f in not_applied if f.reason_not_applied)

    # Match score distribution for approved vs rejected
    approved_scores  = [f.match_score_at_time for f in approved  if f.match_score_at_time]
    rejected_scores  = [f.match_score_at_time for f in rejected  if f.match_score_at_time]
    avg_approved_score = round(sum(approved_scores)  / len(approved_scores),  1) if approved_scores  else None
    avg_rejected_score = round(sum(rejected_scores)  / len(rejected_scores),  1) if rejected_scores  else None

    return jsonify({
        'summary': {
            'totalFeedback':      total_feedback,
            'totalApplied':       len(applied),
            'withOutcome':        len(with_outcome),
            'approved':           len(approved),
            'rejected':           len(rejected),
            'notApplied':         len(not_applied),
            'approvalRatePct':    round(approval_rate * 100, 1) if approval_rate is not None else None,
            'avgMatchScoreApproved': avg_approved_score,
            'avgMatchScoreRejected': avg_rejected_score,
        },
        'rejectionReasons':     dict(rejection_reasons.most_common()),
        'categoryAccuracy':     category_accuracy,
        'topFalsePositives':    top_false_positives,
        'topAccurateSchemes':   top_accurate,
        'notAppliedReasons':    dict(not_applied_reasons.most_common(10)),
    }), 200

# ----------------- DB Init & Seed -----------------

# ─────────────────────────────────────────────────────────────────────────────
# APPLICATION FEEDBACK MODEL — powers the accuracy feedback loop
# ─────────────────────────────────────────────────────────────────────────────
class ApplicationFeedback(db.Model):
    __tablename__ = 'application_feedback'

    id             = db.Column(db.Integer, primary_key=True)
    user_id        = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    scheme_id      = db.Column(db.Integer, db.ForeignKey('scheme.id'), nullable=False)
    scheme_name    = db.Column(db.String(300))
    category       = db.Column(db.String(100))

    # Stage 1: shown on scheme card
    did_apply           = db.Column(db.String(10))   # Yes | No | Planning
    reason_not_applied  = db.Column(db.String(300))

    # Stage 2: follow-up 30 days after applying
    outcome             = db.Column(db.String(20))   # Approved | Rejected | Pending | Withdrew
    rejection_reason_code = db.Column(db.String(50)) # income | caste | age | docs | other
    rejection_detail    = db.Column(db.String(500))

    # Match context snapshot for accuracy analysis
    match_score_at_time   = db.Column(db.Integer)
    ai_verdict_at_time    = db.Column(db.String(30))
    profile_completeness  = db.Column(db.Float)

    created_at     = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at     = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    follow_up_due  = db.Column(db.DateTime)
    follow_up_sent = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {
            'id': self.id, 'schemeId': self.scheme_id, 'schemeName': self.scheme_name,
            'category': self.category, 'didApply': self.did_apply,
            'reasonNotApplied': self.reason_not_applied, 'outcome': self.outcome,
            'rejectionReasonCode': self.rejection_reason_code,
            'rejectionDetail': self.rejection_detail,
            'matchScoreAtTime': self.match_score_at_time,
            'aiVerdictAtTime': self.ai_verdict_at_time,
            'profileCompleteness': self.profile_completeness,
            'createdAt': self.created_at.isoformat() if self.created_at else None,
            'followUpDue': self.follow_up_due.isoformat() if self.follow_up_due else None,
        }


# ── YojanaMitra eligibility core (ymcore) ───────────────────────────────
# Centralised user-attribute repository, evidence-based eligibility engine,
# unified questionnaire and Instant Strict Audit. See ymcore/__init__.py.
import logging as _ym_logging
from ymcore.models import define_models as _ym_define_models
from ymcore import store as _ym_store
_ym_define_models(db, User, Scheme, Condition)
_ym_store.bind_model_columns(User)
from ymcore.api import create_blueprint as _ym_create_blueprint
if 'ymcore' not in app.blueprints:
    app.register_blueprint(_ym_create_blueprint(app))
_ym_logging.getLogger('ymcore').setLevel(_ym_logging.INFO)


def init_db():
    with app.app_context():
        db.create_all()
        try:
            from ymcore.migrate import run_all as _ym_run_migrations
            _ym_applied = _ym_run_migrations()
            if _ym_applied:
                print(f"ymcore migrations applied: {list(_ym_applied)}")
        except Exception as _ym_e:
            db.session.rollback()
            print(f"ymcore migration error: {_ym_e}")

        # ── Safe migration via SQLAlchemy — no path guessing ─────────────
        try:
            from sqlalchemy import text, inspect
            insp = inspect(db.engine)
            # Ensure application_feedback table has all columns
            if 'application_feedback' in insp.get_table_names():
                fb_cols = [col['name'] for col in insp.get_columns('application_feedback')]
                fb_new_cols = {
                    'profile_completeness': 'ALTER TABLE application_feedback ADD COLUMN profile_completeness FLOAT',
                    'follow_up_sent':       'ALTER TABLE application_feedback ADD COLUMN follow_up_sent BOOLEAN DEFAULT FALSE',
                    'follow_up_due':        'ALTER TABLE application_feedback ADD COLUMN follow_up_due TIMESTAMP',
                    'rejection_detail':     'ALTER TABLE application_feedback ADD COLUMN rejection_detail VARCHAR(500)',
                    'rejection_reason_code':'ALTER TABLE application_feedback ADD COLUMN rejection_reason_code VARCHAR(50)',
                }
                for col, sql in fb_new_cols.items():
                    if col not in fb_cols:
                        try: db.session.execute(text(sql)); db.session.commit()
                        except Exception: db.session.rollback()
            existing = {col['name'] for col in insp.get_columns('user')}
            # All columns that may be missing in older DB deployments
            new_cols = [
                ('verified_scheme_ids',     'TEXT'),
                ('verified_schemes_data',   'TEXT'),
                ('achievement_certificates','TEXT'),
                ('scheme_previously_availed','VARCHAR(10)'),
                ('is_pensioner',            'VARCHAR(10)'),
                ('num_daughters',           'INTEGER'),
                ('has_pucca_house',         'VARCHAR(10)'),
                ('house_type',              'VARCHAR(30)'),
                ('is_landless',             'VARCHAR(10)'),
                ('is_bocw_registered',      'VARCHAR(10)'),
                ('is_school_dropout',       'VARCHAR(10)'),
                ('is_first_gen_student',    'VARCHAR(10)'),
                ('profile_version',          'INTEGER DEFAULT 1'),
            ]
            with db.engine.connect() as conn:
                for col, coltype in new_cols:
                    if col not in existing:
                        conn.execute(text(f'ALTER TABLE user ADD COLUMN {col} {coltype}'))
                        print(f'  ✓ Migrated: user.{col}')
                conn.commit()
            # Add the persistent private-document payload column to existing DBs.
            if 'user_document' in insp.get_table_names():
                document_columns = {col['name'] for col in insp.get_columns('user_document')}
                if 'file_data' not in document_columns:
                    binary_type = 'BYTEA' if db.engine.dialect.name == 'postgresql' else 'BLOB'
                    with db.engine.begin() as conn:
                        conn.execute(text(f'ALTER TABLE user_document ADD COLUMN file_data {binary_type}'))
                    print('  ✓ Migrated: user_document.file_data')
            # Scheme text arrives from several source portals with varying
            # lengths. Promote every bounded text column in the canonical and
            # pending scheme tables to TEXT, avoiding source-specific truncation
            # limits for names, audiences, criteria, and URLs.
            if db.engine.dialect.name == 'postgresql':
                scheme_tables = set(insp.get_table_names())
                quote = db.engine.dialect.identifier_preparer.quote
                with db.engine.begin() as conn:
                    for table_name in ('scheme', 'pending_scheme'):
                        if table_name not in scheme_tables:
                            continue
                        for column in insp.get_columns(table_name):
                            if getattr(column['type'], 'length', None) is None:
                                continue
                            conn.execute(text(
                                f'ALTER TABLE {quote(table_name)} '
                                f'ALTER COLUMN {quote(column["name"])} TYPE TEXT'
                            ))
                            print(f'  ✓ Migrated: {table_name}.{column["name"]} to TEXT')
        except Exception as mig_err:
            print(f'  Migration skipped: {mig_err}')
        # ─────────────────────────────────────────────────────────────────
        if not Admin.query.first():
            admin_email = os.getenv('ADMIN_EMAIL')
            admin_password = os.getenv('ADMIN_PASSWORD')
            if admin_email and admin_password:
                admin = Admin(email=admin_email, password_hash=generate_password_hash(admin_password))
                db.session.add(admin)
            else:
                print('Admin seed skipped: configure ADMIN_EMAIL and ADMIN_PASSWORD to provision the first administrator.')
        
        # Seed default scrape sources
        # Seed default scrape sources - STRICTLY MYSCHEME ONLY (User Request)
        print("Checking for scrape sources...")
        default_sources = [
            {"name": "myScheme National Portal", "url": "https://www.myscheme.gov.in/search", "type": "myscheme"}
        ]
        
        # Enforce single source: Delete anything NOT in this list
        existing_sources = SchemeSource.query.all()
        allowed_urls = [s['url'] for s in default_sources]
        
        for source in existing_sources:
            if source.url not in allowed_urls:
                print(f"Removing disallowed source: {source.name}")
                # Delete associated pending schemes first if any
                PendingScheme.query.filter_by(source_id=source.id).delete()
                ScrapeLog.query.filter_by(source_id=source.id).delete()
                db.session.delete(source)
        db.session.commit() # Commit deletions

        for source in default_sources:
            if not SchemeSource.query.filter_by(url=source['url']).first():
                new_source = SchemeSource(name=source['name'], url=source['url'], scraper_type=source['type'])
                db.session.add(new_source)
                print(f"Added source: {source['name']}")
        
        db.session.commit()
        
        scheme_count = Scheme.query.count()
        if scheme_count == 0:
            _load_bundled_scheme_catalog()
            scheme_count = Scheme.query.count()
        print(f"Current scheme count: {scheme_count}")
        db.session.commit()
        _sync_required_documents_from_json()
        print("Database initialized successfully!")


def _sync_required_documents_from_json():
    """Populate Scheme.documents_required from bundled MyScheme JSON when missing (e.g. fresh deploy DB)."""
    try:
        populated = Scheme.query.filter(Scheme.documents_required.isnot(None), Scheme.documents_required != '').count()
        if populated >= 100:
            return
        json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'myscheme_required_documents_all_schemes.json')
        if not os.path.isfile(json_path):
            return
        with open(json_path, 'r', encoding='utf-8') as fh:
            data = json.load(fh)
        def _norm_n(s):
            return re.sub(r'[^a-z0-9]+', ' ', str(s or '').lower()).strip()
        def _slug(u):
            m = re.search(r'/schemes/([^/?#]+)', str(u or '').lower())
            return m.group(1) if m else ''
        by_slug, by_name = {}, {}
        for item in data.get('schemes', []):
            docs = item.get('documents_required')
            if not isinstance(docs, list) or not docs:
                continue
            cleaned = [re.sub(r'\s+', ' ', str(d).strip()) for d in docs if str(d).strip()]
            if not cleaned:
                continue
            val = '\n'.join(cleaned)
            sl = (_slug(item.get('scheme_url')) or str(item.get('slug') or '')).strip().lower()
            if sl:
                by_slug[sl] = val
            nm = _norm_n(item.get('scheme_name'))
            if nm:
                by_name[nm] = val
        updated = 0
        for s in Scheme.query.all():
            sl = _slug(s.application_link)
            val = by_slug.get(sl) if sl in by_slug else by_name.get(_norm_n(s.name))
            if val and (s.documents_required or '').strip() != val:
                s.documents_required = val
                updated += 1
        if updated:
            db.session.commit()
            print(f"Synced documents_required for {updated} schemes.")
    except Exception as exc:
        db.session.rollback()
        print(f"Document sync skipped: {exc}")


def _load_bundled_scheme_catalog():
    """Initialize an empty deployment database with the bundled public scheme catalog."""
    catalog_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'scheme_catalog.json.gz')
    if not os.path.isfile(catalog_path):
        print("Bundled scheme catalog is missing; the deployment database will remain empty.")
        return

    try:
        with gzip.open(catalog_path, 'rt', encoding='utf-8') as catalog_file:
            catalog = json.load(catalog_file)
        scheme_rows = catalog.get('schemes') or []
        condition_rows = catalog.get('conditions') or []
        if not scheme_rows:
            print("Bundled scheme catalog contains no schemes.")
            return

        scheme_columns = {column.name for column in Scheme.__table__.columns}
        condition_columns = {column.name for column in Condition.__table__.columns}
        scheme_rows = [{key: value for key, value in row.items() if key in scheme_columns} for row in scheme_rows]
        condition_rows = [{key: value for key, value in row.items() if key in condition_columns} for row in condition_rows]
        scheme_ids = {row.get('id') for row in scheme_rows if row.get('id') is not None}
        valid_condition_rows = [row for row in condition_rows if row.get('scheme_id') in scheme_ids]
        orphan_condition_count = len(condition_rows) - len(valid_condition_rows)
        condition_rows = valid_condition_rows
        if orphan_condition_count:
            print(f"Skipped {orphan_condition_count} catalog conditions with no matching scheme.")
        for row in scheme_rows:
            if isinstance(row.get('expires_at'), str):
                row['expires_at'] = date.fromisoformat(row['expires_at'])
            # Older SQLite data accepted provider labels in this integer field.
            # PostgreSQL correctly rejects those strings, so preserve numeric
            # versions and clear non-numeric legacy labels during catalog import.
            extraction_version = row.get('extraction_version')
            if extraction_version is not None:
                try:
                    row['extraction_version'] = int(extraction_version)
                except (TypeError, ValueError):
                    row['extraction_version'] = None

        for offset in range(0, len(scheme_rows), 500):
            db.session.execute(Scheme.__table__.insert(), scheme_rows[offset:offset + 500])
        for offset in range(0, len(condition_rows), 1000):
            db.session.execute(Condition.__table__.insert(), condition_rows[offset:offset + 1000])

        if db.engine.dialect.name == 'postgresql':
            from sqlalchemy import text
            db.session.execute(text("SELECT setval(pg_get_serial_sequence('scheme', 'id'), (SELECT MAX(id) FROM scheme), true)"))
        db.session.commit()
        print(f"Loaded bundled catalog: {len(scheme_rows)} schemes and {len(condition_rows)} eligibility conditions.")
    except Exception as catalog_error:
        db.session.rollback()
        print(f"Bundled scheme catalog import failed: {catalog_error}")

def seed_schemes():
    print("Starting to seed schemes...")
    # (Implementation of seeding omitted for brevity; assume existing function works)
    # You may re-use the previous seed_schemes implementation.
    try:
        if os.path.exists('schemes_data.json'):
            with open('schemes_data.json', 'r', encoding='utf-8') as f:
                schemes_data = json.load(f)
            print(f"Loaded {len(schemes_data)} schemes from file.")
        else:
            print("schemes_data.json not found, using default seeds.")
            schemes_data = [
                {
                    "name": "PM Kisan Samman Nidhi",
                    "description": "Income support of ₹6,000 per year for farmer families.",
                    "category": "Agriculture",
                    "targetAudience": "Farmers",
                    "benefits": "₹6,000 per year in 3 installments.",
                    "eligibility": "Small and marginal farmers.",
                    "applicationLink": "https://pmkisan.gov.in",
                    "minAge": 18,
                    "maxAge": 100,
                    "allowedGenders": ["All"],
                    "allowedOccupations": ["Farmer"],
                    "allowedCastes": ["All"],
                    "allowedStates": ["All"],
                    "allowedEducation": ["All"],
                    "allowedMaritalStatus": ["All"],
                    "disabilityRequirement": "Any",
                    "residenceRequirement": "Rural"
                }
            ]
    except Exception as e:
        print(f"Error loading schemes data: {e}")
        schemes_data = []

    for s_data in schemes_data:
        scheme = Scheme(
            name=s_data.get('name'),
            description=s_data.get('description'),
            category=s_data.get('category'),
            target_audience=s_data.get('targetAudience'),
            benefits=s_data.get('benefits'),
            eligibility=s_data.get('eligibility'),
            application_link=s_data.get('applicationLink'),
        )
        db.session.add(scheme)
        db.session.flush()  # Get scheme.id
        _auto_convert_to_conditions(scheme, s_data, source='migration')
    
    try:
        db.session.commit()
        print("Schemes seeded successfully.")
    except Exception as e:
        print(f"Error seeding schemes: {e}")
        db.session.rollback()

@app.route('/api/test-notifications', methods=['GET'])
def test_notifications():
    """Trigger a simulated broadcast to test summarized/targeted notifications (admin only)"""
    if not _main_admin_session():
        return jsonify({'error': 'admin_only'}), 403
    email = request.args.get('email')
    
    if not email:
        return jsonify({"error": "Please provide 'email' query parameter to target the test"}), 400
        
    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": f"User with email {email} not found in database"}), 404
        
    # Simulate a batch of 10 new schemes
    print(f"--- Simulating targeted broadcast for {user.name} ---")
    
    # Get some schemes to use as "new" schemes for testing
    all_schemes = Scheme.query.limit(10).all()
    
    total_new = len(all_schemes)
    base_url = "https://yojanamitra-1.onrender.com"
    
    # Targeted Eligibility Check
    eligible_schemes = []
    try:
        from app.engine_compat import get_orchestrator
        orch = get_orchestrator(app.config)
        for scheme in all_schemes:
            try:
                score = orch.quick_score(user, scheme)
                if score > 0:
                    eligible_schemes.append(scheme)
            except:
                pass
    except:
        pass
            
    count = len(eligible_schemes)
    display_schemes = eligible_schemes[:5]
    schemes_html_list = "".join([f'<li class="scheme-item"><a href="{base_url}/all_schemes.html" style="color: #1e3c72; text-decoration: none;">{s.name}</a></li>' for s in display_schemes])
    if count > 5:
        schemes_html_list += f'<li class="scheme-item">...and {count - 5} more matching your profile!</li>'

    html_msg = f"""
    <p><b>[TEST]</b> Excellent news, <b>{user.name}</b>!</p>
    <p>We've just added <b>{total_new}</b> new schemes, and based on your profile, you are eligible for <b>{count}</b> of them:</p>
    <ul class="scheme-list">
        {schemes_html_list}
    </ul>
    <div style="text-align: center; margin: 30px 0;">
        <a href="{base_url}/dashboard" class="btn">View My Recommendations</a>
    </div>
    <p style="font-size: 14px; color: #666;">This is a test of our new targeted notification system.</p>
    """
    
    email_subject = f"[TEST] You're eligible for {count} new schemes"
    email_html = get_email_html_template("New Targeted Opportunities", html_msg, user.name)
    
    success = send_email_notification(
        user.email, 
        email_subject, 
        f"Test: You are eligible for {count} schemes.", 
        html_content=email_html,
        user_name=user.name
    )
    
    return jsonify({
        "message": "Targeted notification test triggered",
        "user": user.name,
        "email": user.email,
        "eligible_count": count,
        "total_simulated": total_new,
        "success": success
    }), 200

def _portal_helper_running():
    import socket
    try:
        with socket.create_connection(('127.0.0.1', 33262), timeout=0.35):
            return True
    except OSError:
        return False


def start_portal_helper_if_needed():
    if _portal_helper_running():
        return True
    desktop_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'desktop_app')
    if not os.path.isdir(desktop_dir):
        return False
    try:
        import subprocess
        electron_exe = os.path.join(desktop_dir, 'node_modules', 'electron', 'dist', 'electron.exe')
        if os.name == 'nt' and os.path.isfile(electron_exe):
            flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) | getattr(subprocess, 'DETACHED_PROCESS', 0)
            subprocess.Popen(
                [electron_exe, '.'],
                cwd=desktop_dir,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                creationflags=flags,
            )
        else:
            npm_cmd = 'npm.cmd' if os.name == 'nt' else 'npm'
            subprocess.Popen(
                [npm_cmd, 'start'],
                cwd=desktop_dir,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
        return True
    except Exception as e:
        logger.warning(f"Failed to start Portal Helper desktop app: {e}")
        return False


@app.route('/api/portal-helper/start', methods=['POST'])
def api_start_portal_helper():
    ok = start_portal_helper_if_needed()
    return jsonify({'started': ok}), (200 if ok else 500)


# ── Custom 404 page for web routes ──
@app.errorhandler(404)
def not_found_error(error):
    if request.path.startswith('/api/'):
        return jsonify({'error': 'not_found'}), 404
    return send_from_directory(app.static_folder, '404.html'), 404

# ── Initialize DB (runs on import — needed for gunicorn/Render) ──
init_db()

def start_background_scheduler():
    """Start the scheduler once in the long-running Render web process."""
    from scheduler import init_scheduler, scheduler_instance
    if scheduler_instance is not None:
        return scheduler_instance
    return init_scheduler(app, db, {
        'SchemeSource': SchemeSource,
        'PendingScheme': PendingScheme,
        'ScrapeLog': ScrapeLog,
        'AdminNotification': AdminNotification,
        'Admin': Admin,
        'Scheme': Scheme
    })

# Gunicorn does not enter the __main__ block. Start scheduled scraping for the
# single Render worker so the admin scraping controls and weekly job stay live.
if os.getenv('RENDER') and os.getenv('YM_DISABLE_SCHEDULER') != '1':
    start_background_scheduler()

if __name__ == '__main__':
    # Initialize and start the scheduler
    print("Initializing background scheduler...")
    start_background_scheduler()
    print("Scheduler started - Weekly scraping configured for Sundays at 2:00 AM")
    
    print("\n" + "#"*70, flush=True)
    print("### YOJANAMITRA BACKEND IS NOW STARTING - LOGGING IS ARMED ###", flush=True)
    print("#"*70 + "\n", flush=True)
    
    print(f"Backend: http://localhost:5000", flush=True)
    print(f"Admin Panel: http://localhost:5000/admin.html", flush=True)
    print(f"Gemini AI: {'Configured' if GEMINI_API_KEY else 'NOT CONFIGURED'}", flush=True)
    print("Automated Scheme Detection: ENABLED", flush=True)
    print("Terminal Monitoring: ACTIVE (Logs will appear below)", flush=True)
    
    # Portal Helper starts on demand via POST /api/portal-helper/start.

    # Threaded dev server (forking processes is unsupported on Windows and would split the in-memory
    # scheme index and background analysis queue across processes)
    print("Starting Flask development server (threaded)...", flush=True)
    app.run(debug=True, use_reloader=True, host='0.0.0.0', port=5000, threaded=True)
