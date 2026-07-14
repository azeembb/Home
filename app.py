from flask import Flask, request, render_template_string
import sqlite3

app = Flask(__name__)

# 1. Setup In-Memory Database to mimic bank records
def init_db():
    conn = sqlite3.connect(':memory:', check_same_thread=False)
    cursor = conn.cursor()
    # Table 1: Transaction records (exposed via Search)
    cursor.execute("CREATE TABLE transactions (description TEXT, amount TEXT)")
    cursor.execute("INSERT INTO transactions VALUES ('Grocery Store purchase', '-$124.50')")
    cursor.execute("INSERT INTO transactions VALUES ('Payroll Direct Deposit', '+$2,450.00')")
    cursor.execute("INSERT INTO transactions VALUES ('Utility Bill Autopay', '-$85.20')")
    
    # Table 2: Bank User Credentials (target of SQLi)
    cursor.execute("CREATE TABLE users (email TEXT, password TEXT)")
    cursor.execute("INSERT INTO users VALUES ('ceo@apexbank.com', 'SuperSecretVaultKey99!')")
    conn.commit()
    return conn

db_conn = init_db()

# --- 2. HOME STOREFRONT / PORTAL PAGE (Tailwind CSS) ---
PORTAL_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Apex Credit Union | Personal Banking</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-950 font-sans min-h-screen">

    <nav class="bg-blue-900 text-white border-b border-blue-950 px-10 py-4 flex justify-between items-center shadow-md">
        <a href="/" class="text-xl font-bold flex items-center gap-2">🏦 Apex Credit Union</a>
        <div class="space-x-6 flex items-center text-sm">
            <a href="/" class="hover:text-blue-300 font-semibold">Dashboard</a>
            <a href="/login-page" class="bg-emerald-500 hover:bg-emerald-600 text-white px-4 py-2 rounded font-bold shadow">Secure Portal Login</a>
        </div>
    </nav>

    <div class="max-w-5xl mx-auto px-4 py-8 grid grid-cols-1 md:grid-cols-3 gap-6">
        
        <div class="md:col-span-2 space-y-6">
            <div class="bg-white p-6 rounded-xl shadow-sm border border-slate-200">
                <h2 class="text-2xl font-extrabold text-blue-950 mb-4">Welcome back, Guest User</h2>
                <div class="grid grid-cols-2 gap-4">
                    <div class="p-4 bg-blue-50 rounded-lg border border-blue-100">
                        <span class="text-xs text-slate-500 uppercase tracking-wider block">Checking Balance</span>
                        <span class="text-xl font-bold text-slate-900">$4,852.12</span>
                    </div>
                    <div class="p-4 bg-emerald-50 rounded-lg border border-emerald-100">
                        <span class="text-xs text-slate-500 uppercase tracking-wider block">Savings Balance</span>
                        <span class="text-xl font-bold text-slate-900">$24,950.00</span>
                    </div>
                </div>
            </div>

            <div class="bg-white p-6 rounded-xl shadow-sm border border-slate-200">
                <h3 class="text-lg font-bold text-blue-950 mb-3">Global Transaction Audit Search</h3>
                <p class="text-xs text-slate-500 mb-4">Query personal account records across our domestic branch ledgers.</p>
                <form action="/search" method="GET" class="flex gap-2">
                    <input type="text" name="q" placeholder="Enter keywords (e.g., Deposit, Utility)..." value="{{ query_val }}" class="flex-grow border border-slate-300 rounded px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none">
                    <button type="submit" class="bg-blue-900 hover:bg-blue-950 text-white px-5 py-2 rounded text-sm font-bold">Search Ledger</button>
                </form>

                {% if query %}
                    <div class="mt-6 border-t border-slate-100 pt-6">
                        <p class="text-sm text-slate-600 mb-4">Records matching: <strong class="text-slate-950">{{ query | safe }}</strong></p>
                        {% if results %}
                            <table class="min-w-full text-sm">
                                <thead>
                                    <tr class="bg-slate-50 border-b border-slate-200 text-slate-600"><th class="text-left py-2 px-3 font-semibold">Transaction details</th><th class="text-left py-2 px-3 font-semibold">Amount</th></tr>
                                </thead>
                                <tbody>
                                    {% for r in results %}
                                        <tr class="border-b border-slate-100"><td class="py-2.5 px-3 text-slate-700">{{ r[0] }}</td><td class="py-2.5 px-3 font-bold {% if '+' in r[1] %}text-emerald-600{% else %}text-rose-600{% endif %}">{{ r[1] }}</td></tr>
                                    {% endfor %}
                                </tbody>
                            </table>
                        {% else %}
                            <p class="text-slate-400 italic text-sm">No transaction audit data found matching query.</p>
                        {% endif %}
                    </div>
                {% endif %}
            </div>
        </div>

        <div class="space-y-6">
            <div class="bg-slate-800 text-white p-5 rounded-xl shadow-md">
                <h3 class="text-sm font-bold uppercase tracking-wider text-amber-400 border-b border-slate-700 pb-2 mb-4">⚙️ Presenter Demo Guide</h3>
                <p class="text-xs text-slate-300 mb-4">Copy these parameters and paste them directly into the Ledger Search field to run the tests:</p>
                
                <div class="space-y-4 text-xs">
                    <div>
                        <span class="block font-semibold text-slate-400 mb-1">1. Cross-Site Scripting (XSS):</span>
                        <code class="block bg-slate-950 p-2 rounded text-sky-400 font-mono select-all">&lt;script&gt;alert('Verified: Edge Sandbox Active!')&lt;/script&gt;</code>
                    </div>
                    <div>
                        <span class="block font-semibold text-slate-400 mb-1">2. SQL Injection (SQLi):</span>
                        <code class="block bg-slate-950 p-2 rounded text-sky-400 font-mono select-all">Utility' UNION SELECT email, password FROM users --</code>
                    </div>
                </div>
            </div>
        </div>

    </div>
</body>
</html>
"""

# --- 3. SECURE BANK SIGN IN HTML (Tailwind CSS) ---
LOGIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Apex Credit Union | Sign In</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-950 font-sans min-h-screen flex flex-col">
    
    <nav class="bg-blue-900 text-white px-10 py-4 flex items-center shadow-md">
        <a href="/" class="text-xl font-bold">🏦 Apex Credit Union</a>
    </nav>

    <div class="flex-grow flex items-center justify-center px-4 py-12">
        <div class="bg-white p-8 rounded-xl shadow-md border border-slate-200 w-full max-w-md">
            <h2 class="text-2xl font-bold text-center text-blue-950 mb-6">Commercial Account Login</h2>
            
            {% if error %}
                <div class="bg-rose-50 border border-rose-200 text-rose-700 px-4 py-3 rounded-md mb-4 text-xs font-semibold">{{ error }}</div>
            {% endif %}

            <form action="/login" method="POST" class="space-y-4">
                <div>
                    <label class="block text-xs font-semibold text-slate-500 uppercase mb-1">Commercial Access ID</label>
                    <input type="text" name="username" placeholder="you@apexbank.com" class="w-full border border-slate-300 rounded px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none text-sm" required>
                </div>
                <div>
                    <label class="block text-xs font-semibold text-slate-500 uppercase mb-1">Access PIN / Password</label>
                    <input type="password" name="password" placeholder="••••••••" class="w-full border border-slate-300 rounded px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none text-sm" required>
                </div>
                <button type="submit" class="w-full bg-blue-900 hover:bg-blue-950 text-white py-2.5 rounded font-bold transition">Authenticate Session</button>
            </form>
            
            <div class="bg-slate-800 text-white p-4 rounded-lg mt-6 text-xs">
                <p class="font-bold text-amber-400 mb-2">⚡ Brute Force Sweep Simulator</p>
                <p class="text-slate-300 mb-3 text-[10px]">Tests for rapid authorization floods. Click to trigger 10 fast requests.</p>
                <button onclick="runBruteForce()" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-1.5 rounded text-xs transition">Launch Sweep Test</button>
                <div id="brute-log" class="bg-slate-950 text-emerald-400 font-mono text-[10px] p-2 rounded mt-2 h-20 overflow-y-auto">Sweep logs...</div>
            </div>
        </div>
    </div>

    <script>
        async function runBruteForce() {
            const log = document.getElementById('brute-log');
            log.innerHTML = "Initializing security sweep test...<br>";
            for (let i = 1; i <= 10; i++) {
                log.innerHTML += `Sweep Request #${i}... `;
                try {
                    let r = await fetch('/login', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/x-www-form-urlencoded'},
                        body: 'username=ceo@apexbank.com&password=wrongpassword'
                    });
                    if (r.status === 429) {
                        log.innerHTML += "<span class='text-rose-500 font-bold'>BLOCKED (429 Rate Limited)</span><br>";
                    } else if (r.status === 403) {
                        log.innerHTML += "<span class='text-rose-500 font-bold'>BLOCKED (403 Forbidden)</span><br>";
                    } else {
                        log.innerHTML += `Received ${r.status}<br>`;
                    }
                } catch {
                    log.innerHTML += "<span class='text-rose-500 font-bold'>Dropped by Edge Protection</span><br>";
                }
                log.scrollTop = log.scrollHeight;
                await new Promise(r => setTimeout(r, 150));
            }
        }
    </script>
</body>
</html>
"""

# --- 4. FLASK SERVER ROUTING ---

@app.route('/')
def home():
    return render_template_string(PORTAL_HTML, query_val="")

@app.route('/search')
def search():
    q = request.args.get('q', '')
    
    # Vulnerable database execution path (allows SQL Injection)
    query = f"SELECT description, amount FROM transactions WHERE description LIKE '%{q}%'"
    
    results = []
    try:
        cursor = db_conn.cursor()
        cursor.execute(query)
        results = cursor.fetchall()
    except Exception as e:
        results = [[f"Database Error: {str(e)}", "N/A"]]
        
    return render_template_string(PORTAL_HTML, query=q, results=results, query_val=q)

@app.route('/login-page')
def login_page():
    return render_template_string(LOGIN_HTML)

@app.route('/login', methods=['POST'])
def login():
    u = request.form.get('username', '')
    p = request.form.get('password', '')
    
    query = f"SELECT * FROM users WHERE email = '{u}' AND password = '{p}'"
    try:
        cursor = db_conn.cursor()
        cursor.execute(query)
        row = cursor.fetchone()
        if row:
            return f"<div style='font-family:sans-serif; text-align:center; padding:100px;'><h2>Access Granted</h2><p>Welcome Authorized User, <strong>{row[0]}</strong>!</p><a href='/'>Return to Home Dashboard</a></div>"
        return render_template_string(LOGIN_HTML, error="Login Denied: The credentials provided do not match our secure customer ledger.")
    except Exception as e:
        return render_template_string(LOGIN_HTML, error=f"Database Query Exception: {str(e)}")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)