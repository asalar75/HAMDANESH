# PHASE-00-QC — روش بازتولید بررسی‌های مستندات

> ابزار ممیزی مستندات است، **نه کد محصولی**. اسکریپت در مخزن به‌صورت فایل اجرایی نگهداری نمی‌شود؛ متن آن در همین سند است. سابقه: `qc.py` در اجرای قبلی فایل **موقت/محلی** (خارج از مخزن) بود؛ در این دور متن کامل آن (با بررسی‌های `currency`/`IRT` و D-23) اینجا ثبت شد.
>
> این بررسی‌ها ساختاری/متنی‌اند و **جایگزین** اجرای PostgreSQL، تست مهاجرت، CI واقعی، تست محصولی یا بررسی حقوقی نیستند.

## بازتولید
از ریشهٔ مخزن، متن بلوک پایتون را در یک فایل موقت **خارج از مخزن** (مثلاً `/tmp/qc.py`) ذخیره و اجرا کنید: `python3 -I /tmp/qc.py`.

```python
import re,glob,os
files=['README.md','CLAUDE.md','CHANGELOG.md','NEXT.md']+sorted(glob.glob('docs/*.md'))+['docs/reports/PHASE-00-REPORT.md']
allf=files+sorted(glob.glob('docs/prompts/*.md'))
txt={f:open(f,encoding='utf-8').read() for f in allf}
bad=[(f,m.group(1)) for f,t in txt.items() for m in re.finditer(r'\]\(([^)#\s]+)(#[^)]*)?\)',t) if not m.group(1).startswith('http') and not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(f),m.group(1))))]
print('LINKS_BAD',len(bad),bad)
dec=txt['docs/DECISIONS.md']
defined={d.strip('*') for d in re.findall(r'^\| (\*{0,2}(?:D|P|OQ)-[A-Z0-9-]+)',dec,re.M)}
used=set()
for f in files: used|=set(re.findall(r'\b(?:D-\d+|P-\d+|OQ-[A-Z0-9]+(?:-[A-Z]+)*)\b',txt[f]))
print('UNDEFINED_IDS',sorted(u for u in used-defined))
sec=lambda a,b:dec[dec.index(a):dec.index(b)]
D=re.findall(r'^\| (D-\d+)',sec('## 1.','### 1.1'),re.M)
Pa=re.findall(r'^\| (P-\d+)',sec('### 1.1','## 2.'),re.M)
Pp=re.findall(r'^\| (P-\d+)',sec('## 2.','## 3.'),re.M)
s3=dec.index('## 3.');s33=dec.index('### 3.3');s4=dec.index('## 4.')
oq=re.findall(r'^\| (OQ-[A-Z0-9-]+)',dec[s3:s33],re.M)
oqr=re.findall(r'^\| (OQ-[A-Z0-9-]+)',dec[s33:s4],re.M)
print('COUNTS D',len(D),'P_approved',len(Pa),'P_proposed',len(Pp),'OQ_open',len(oq),'OQ_resolved',len(oqr))
print('OQ_open_list',oq);print('P_proposed',Pp)
v7=[(f,i) for f in files for i,l in enumerate(txt[f].split('\n'),1) if re.search('uuidv?7',l,re.I)]
print('UUIDV7_FILES',sorted({f for f,_ in v7}))
# currency: every IRT mention must be flagged unapproved (excluding dated CHANGELOG history and prompts)
irt=[(f,i) for f in files if f not in('CHANGELOG.md','docs/reports/PHASE-00-REPORT.md') for i,l in enumerate(txt[f].split('\n'),1) if 'IRT' in l and 'تأییدنشده' not in l]
print('IRT_UNFLAGGED',irt)
db=txt['docs/DATABASE.md']
print('CURRENCY_ROWS_NN_DEFINITE',len(re.findall(r"currency \| char\(3\) NN",db)))
print('IRT_CHECK_OR_DEFAULT',len(re.findall(r"currency\s*=\s*'IRT'|default 'IRT'",db)))
# D-23: currency removed from exactly the 11 MVP tables; kept in the 7 future tables
import subprocess
MVP=['experts_services','booking_bookings','consultations_consultations','payments_orders','payments_payments','payments_refunds','payments_invoices','ledger_accounts','ledger_lines','wallet_wallets','wallet_withdrawal_requests']
FUT=['subscriptions_plans','learning_courses','learning_webinars','organizations_services','projects_projects','projects_bids','projects_contracts']
blocks={};cur=None
for l in db.split('\n'):
    if l.startswith('## '): cur=None
    m=re.match(r'### (\S+)',l)
    if m: cur=m.group(1); blocks[cur]=[]
    elif cur: blocks[cur].append(l)
has=lambda n:any('currency' in l for l in blocks.get(n,[]))
print('MVP_TABLES_WITH_CURRENCY',[n for n in MVP if has(n)],'of',len(MVP))
print('FUTURE_TABLES_WITH_CURRENCY',sum(has(n) for n in FUT),'of',len(FUT))
tomans=lambda s:set(re.findall(r'[a-z_]+_toman',s))
prev=subprocess.run(['git','show','HEAD:docs/DATABASE.md'],capture_output=True,text=True,encoding='utf-8').stdout
print('TOMAN_NAMES_PREV_VS_NOW',len(tomans(prev)),len(tomans(db)),'diff',sorted(tomans(prev)^tomans(db)))
```

## فرمان‌های shell (از ریشهٔ مخزن)

```bash
# اسکن الگوی راز (گزارش و همین سند به‌دلیل ذکر الگوها مستثنا شده‌اند؛ جایگزین gitleaks نیست)
grep -rnE 'AKIA|-----BEGIN|sk-[A-Za-z0-9]{20}|ghp_' --include='*.md' --exclude-dir=qa --exclude=PHASE-00-REPORT.md . | wc -l
# فایل غیر Markdown (نباید کد/فایل اجرایی باشد)
find . -path ./.git -prune -o -type f ! -name '*.md' -print | wc -l
# بازار پروژه‌ها فقط با برچسب پس از MVP
grep -n '^## 19\|^### 9.9' docs/DATABASE.md docs/API.md
# ستون‌های currency (باید فقط در ۷ جدول آینده باشد؛ D-23)
grep -n 'currency' docs/DATABASE.md
# تغییر نسبت به main
git diff --stat c23346d93ae011c19db9788478f64f32a731c9a3 HEAD | tail -1
```

## محدودیت‌ها
بررسی سازگاری معنایی بین اسناد، قاعدهٔ Push/SMS، و جهت وابستگی فازهای 05/06 **بازبینی دستی** بوده و خروجی خودکار ندارد؛ در گزارش NOT VERIFIED ثبت شده‌اند.
