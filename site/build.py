#!/usr/bin/env python3
"""Build the public, crawlable ASC website using only Python's standard library."""
from pathlib import Path
import ast, os, json, html, shutil, hashlib, zipfile
from datetime import date
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'site'/'dist'
URL=os.environ.get('ASC_SITE_URL','https://asc-screen-mirroring.wanderingfable4.chatgpt.site').rstrip('/')
VERSION='0.6.0'
# A release website must never relabel development code as an older release ZIP.
tree=ast.parse((ROOT/'asc'/'__init__.py').read_text())
source_version=next(ast.literal_eval(node.value) for node in tree.body
                    if isinstance(node,ast.Assign) and any(isinstance(target,ast.Name) and target.id=='__version__' for target in node.targets))
if source_version != VERSION:
 raise SystemExit(f'Website release is {VERSION}, but source is {source_version}. Build from the matching release checkout; public downloads were not changed.')
REPO='https://github.com/devTejasMokarkar/ASC'
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'assets').mkdir(exist_ok=True)
shutil.copyfile(ROOT/'site'/'style.css',OUT/'assets'/'style.css')
for name in ('asc-mark.svg','asc-wordmark.svg'):
 shutil.copyfile(ROOT/'assets'/'brand'/name,OUT/'assets'/name)
shutil.copyfile(ROOT/'screenshots'/'asc-connect.png',OUT/'assets'/'asc-desktop.png')
(OUT/'downloads').mkdir(exist_ok=True)
deb=f'asc-screenmirror_{VERSION}_all.deb'
if not (ROOT/'dist'/deb).exists():
 raise SystemExit('Build the Linux package first: python3 packaging/build_deb.py')
shutil.copyfile(ROOT/'dist'/deb,OUT/'downloads'/deb)
source=OUT/'downloads'/f'ASC-{VERSION}-source.zip'
with zipfile.ZipFile(source,'w',zipfile.ZIP_DEFLATED) as z:
 for directory in ('asc','assets','docs','tests','packaging','.github'):
  for file in sorted((ROOT/directory).rglob('*')):
   if file.is_file() and '__pycache__' not in file.parts and file.suffix!='.pyc':
    z.write(file,Path(f'ASC-{VERSION}')/file.relative_to(ROOT))
 for name in ('README.md','LICENSE','CONTRIBUTING.md','SECURITY.md','run.sh','run.bat','run.command'):
  z.write(ROOT/name,Path(f'ASC-{VERSION}')/name)
checksums=''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in (OUT/'downloads'/deb,source))
(OUT/'downloads'/'SHA256SUMS.txt').write_text(checksums)

def link(path,label,cls=''):
 return f'<a class="{cls}" href="{path}">{label}</a>'

def buttons():
 return f'<div class="actions">{link("/download/","Get ASC for Linux","button")}{link(REPO,"View source","button secondary")}</div>'

FAQ=[
('Can I mirror my Apple iPhone screen to a laptop for free?', 'Yes. An iPhone can mirror to a compatible AirPlay receiver on a computer. ASC is a free, open-source receiver companion with a guided Linux preview. Windows and macOS source support is experimental. There is no ASC watermark, time limit, account, or subscription.'),
('How do I mirror my iPhone to a Linux laptop?', 'Install the ASC Linux package, connect both devices to the same local network, and select Start. On your iPhone, open Control Center, tap Screen Mirroring, and choose ASC. If iOS asks for a code, select Show code in ASC. The mirrored screen opens in a separate window.'),
('Does ASC work on Windows and macOS?', 'ASC includes platform-specific engine discovery, configuration paths, and video-output handling for Windows and macOS. Those are experimental source previews: there are no verified one-click Windows or macOS installers yet. Linux is the only platform with a previously confirmed iPhone video session on the development computer.'),
('Do I need to install an app on my iPhone?', 'No iPhone app is required for this Wi-Fi flow. Use the Screen Mirroring control already on your iPhone or iPad. You must choose ASC and approve any requested code on the device yourself.'),
('Can ASC mirror my iPhone over a USB cable?', 'Not in this release. USB setup helps request and check computer trust. It does not carry the screen video. ASC currently receives mirroring over the local network.'),
('What is the AirPlay code, and where do I find it?', 'The AirPlay code helps pair a device with the receiver. Start ASC, follow the guide to its final step, and select Show code. Enter the displayed four digits on the iPhone if it asks. The code changes when you start a new receiver session.'),
('Why does my iPhone say Screen Mirroring but no video appears?', 'Check the separate video window, then stop and restart mirroring. On Linux, try Settings, More settings, Compatibility video, save, and restart the receiver. Open Help and run the component check. See the troubleshooting guide for network and decoder checks.'),
('Can I control my iPhone with my laptop keyboard and mouse?', 'ASC mirrors screen and sound. Remote iPhone touch, keyboard, and mouse control are not included.'),
('Does screen mirroring need the internet?', 'The mirroring stream stays on your local network. Internet access is needed to download ASC and any missing dependencies. Once those are installed, the Wi-Fi mirroring flow does not require an ASC cloud account.'),
('Is ASC open source, and can I use it commercially?', 'ASC code is licensed GPL-3.0-only. The license allows use, including commercial use; redistribution and modifications have license obligations. Read the included license. UxPlay and system media libraries retain their own licenses.'),
]

def faq_markup(items):
 return '<div class="questions">'+''.join(f'<details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>' for q,a in items)+'</div>'

def platform_cards():
 return '''<div class="platforms"><article><span class="tag">PUBLIC PREVIEW</span><h3>Linux</h3><p>Ubuntu/Debian installer with dependencies handled by the package manager. Other distributions can run the source.</p><a href="/guides/mirror-iphone-to-linux/">Linux guide</a></article><article><span class="tag muted">EXPERIMENTAL SOURCE</span><h3>Windows</h3><p>Platform handling is included. UxPlay setup is still required; a verified native installer is not available yet.</p><a href="/guides/mirror-iphone-to-windows/">Windows guide</a></article><article><span class="tag muted">EXPERIMENTAL SOURCE</span><h3>macOS</h3><p>Source support includes Mac configuration paths and receiver discovery. A signed Mac app is not available yet.</p><a href="/guides/mirror-iphone-to-mac/">Mac guide</a></article></div>'''


pages={}
pages['/']=(
'ASC — Free iPhone Screen Mirroring for Linux',
'Mirror your iPhone or iPad to a Linux laptop for free with ASC. Open source, no watermark or time limit. Windows and macOS source guides included.',
f'''<section class="hero"><div><p class="eyebrow">FREE SOFTWARE. A BIGGER VIEW.</p><h1>Your iPhone.<br>Your laptop.<br><span>No price tag.</span></h1><p class="lead">Mirror your iPhone screen with a simple guide and a little less guesswork. Free, open source, and made to stay that way.</p>{buttons()}<p class="caption">Linux preview available · Windows &amp; macOS source previews</p></div><div class="hero-art"><div class="art-top"><img src="/assets/asc-mark.svg" width="38" height="38" alt=""><span>Screen mirroring, simply.</span></div><div class="device-pair"><div class="mini-phone"><div class="island"></div><span>9:41</span><small>Your screen.</small><div class="phone-shapes"></div></div><div class="mini-screen"><div class="mini-toolbar">ASC <span>Free &amp; open source</span></div><div class="mirror-paper"><span>More room<br>to share.</span><small>On your own network.</small></div></div></div><p>iPhone &amp; iPad · AirPlay receiver companion</p></div></section>
<section class="trust-strip" aria-label="ASC commitments"><span>Always free to use</span><span>No watermark or time limit</span><span>No account or ads</span><span>GPLv3 source code</span></section>
<section class="section"><div class="section-heading"><p class="eyebrow">A SMALL APP, A CLEAR NEXT STEP</p><h2>Less setup confusion.<br>More screen to work with.</h2><p>Show an app, explain a process, or share your phone during a lesson. ASC keeps the receiver controls and connection guide together.</p></div><figure class="product-shot"><img src="/assets/asc-desktop.png" width="1000" height="760" loading="lazy" alt="ASC desktop app showing its Wi-Fi connection guide, receiver name, and Start button"><figcaption>Actual ASC interface. Mirrored video opens in a separate, resizable window.</figcaption></figure></section>
<section class="section split"><div><p class="eyebrow">FROM PHONE TO LAPTOP</p><h2>Three things.<br>Then a bigger screen.</h2><p>You choose what to share from your iPhone. ASC helps you get the receiver ready.</p></div><ol class="steps"><li><h3>Get on the same Wi-Fi</h3><p>Connect your laptop and iPhone to the same local network.</p></li><li><h3>Start ASC</h3><p>Follow its guide and keep the receiver ready.</p></li><li><h3>Choose ASC on your iPhone</h3><p>Open Control Center, tap Screen Mirroring, and select ASC. Enter the pairing code if asked.</p></li></ol></section>
<section class="section"><div class="section-heading"><p class="eyebrow">KNOW BEFORE YOU DOWNLOAD</p><h2>Your computer. Your guide.</h2><p>We publish the actual support status, so you know what is ready.</p></div>{platform_cards()}</section>
<section class="section split"><div><p class="eyebrow">QUICK ANSWERS</p><h2>Can I mirror<br>my iPhone for free?</h2><p>Yes—with a compatible receiver. Here is what ASC can do today.</p>{link('/faq/','Read all questions','text-link')}</div>{faq_markup(FAQ[:4])}</section>
<section class="closing"><h2>Your screen, within reach.</h2><p>Start with the Linux preview. Help shape the next platforms.</p>{buttons()}</section>''')

def article(eyebrow,title,intro,body):
 return f'<article class="article"><header><p class="eyebrow">{eyebrow}</p><h1>{title}</h1><p class="lead">{intro}</p></header>{body}</article>'

pages['/download/']=(
'Download ASC — Free iPhone Screen Mirroring | Linux Preview',
'Download ASC 0.6.0 for Ubuntu/Debian or get the source for Linux, Windows, and macOS. Free GPLv3 software with transparent platform status.',
article('ASC 0.6.0 · PUBLIC PREVIEW','A bigger screen.<br>A free download.','Start with the Linux preview. Pick the source if you want to build, inspect, or contribute.',f'''
<div class="download-box"><span class="tag">UBUNTU / DEBIAN</span><h2>ASC for Linux</h2><p>A .deb installer for the desktop interface. The system package manager installs missing UxPlay, media, discovery, and USB components. First installation can need internet and normal administrator approval.</p><div class="actions">{link('/downloads/'+deb,'Download Linux .deb','button')}{link('/guides/mirror-iphone-to-linux/','Installation guide','button secondary')}</div><p class="caption">Version {VERSION} · Public preview · GPL-3.0-only</p></div>
<h2>Source for every platform</h2><p>Python 3.10+ with Tk and a working UxPlay runtime are required. Windows and macOS are experimental source previews; no one-click installers are supplied for them yet.</p><div class="actions">{link('/downloads/'+source.name,'Download source ZIP','button secondary')}{link(REPO,'Browse on GitHub','button secondary')}</div><p>{link('/downloads/SHA256SUMS.txt','Download SHA-256 checksums')} · Checksums check file integrity; they are not a signing certificate.</p>{platform_cards()}
<h2>What was tested?</h2><p>An iPhone video session was manually confirmed on the development Linux laptop before this release. Unit tests passed on Linux, Windows, and macOS with Python 3.10 and 3.12. The Linux desktop UI and package checks also passed in CI. Real iPhone testing on Windows and macOS is still pending.</p><h2>What is not included?</h2><p>USB video, embedded video, iPhone remote control, recording controls, a Windows installer, and a signed Mac app are not included in this preview.</p><h2>Release 0.6.0</h2><ul><li>Stable connection steps, subtle motion, and responsive spacing.</li><li>Dedicated pairing code with Copy feedback.</li><li>Platform-aware configuration, engine lookup, and video outputs.</li><li>Refined ASC connection mark and public setup guides.</li></ul>'''))

pages['/guides/mirror-iphone-to-linux/']=(
'How to Mirror an iPhone to a Linux Laptop for Free | ASC',
'Use ASC to mirror an iPhone or iPad to Ubuntu or Debian over Wi-Fi. Install, connect, find the AirPlay code, and fix a missing video window.',
article('LINUX GUIDE','Mirror your iPhone<br>to a Linux laptop.','Yes, you can mirror an iPhone to Linux for free. ASC guides the Wi-Fi connection and runs a local AirPlay receiver.',f'''
<h2>What you need</h2><p>An iPhone or iPad with Screen Mirroring, a Linux desktop, and a shared local network. Ubuntu/Debian users can use the .deb preview. Other distributions need Python with Tk, UxPlay, and media components installed separately.</p>
<h2>Install ASC on Ubuntu or Debian</h2><p>{link('/download/','Download the Linux package')}, open it with your package installer, and install it. If you prefer a terminal, run this from the directory containing the file:</p><pre><code>sudo apt install ./asc-screenmirror_{VERSION}_all.deb</code></pre><p>Open ASC from your applications menu. The package uses distribution dependencies; it is not an offline bundle.</p>
<h2>Connect the iPhone screen</h2><ol><li>Put your computer and iPhone on the same local network.</li><li>Select <strong>Start</strong> in ASC.</li><li>Open Control Center on the iPhone and tap <strong>Screen Mirroring</strong>.</li><li>Choose <strong>ASC</strong>, or the receiver name you saved.</li><li>If asked for an AirPlay code, select <strong>Show code</strong> in the final ASC guide step and enter it on the iPhone.</li></ol>
<h2>Where does the mirrored screen appear?</h2><p>In a separate resizable video window. The ASC guide remains available. Stop sharing from the iPhone or select Stop in ASC.</p><h2>No picture on Linux?</h2><p>Use Settings, More settings, Compatibility video, save, and restart. This uses software decoding and selects X11 or Wayland output for the session. {link('/help/screen-mirroring-not-working/','Follow the troubleshooting guide')} if it still does not work.</p><p>See {link('https://support.apple.com/en-us/102661','Apple’s Screen Mirroring instructions')} and {link('https://github.com/FDH2/UxPlay','the receiver project')} for upstream information.</p>'''))

pages['/guides/mirror-iphone-to-windows/']=(
'Can You Mirror an iPhone to a Windows Laptop? | ASC Guide',
'Learn the Windows status of ASC iPhone screen mirroring, source requirements, AirPlay setup, and why a native Windows installer is not ready yet.',
article('WINDOWS GUIDE · EXPERIMENTAL','Can I mirror my iPhone<br>to a Windows laptop?','A compatible AirPlay receiver can receive an iPhone screen on Windows. ASC has experimental Windows source support, not a verified native Windows release.',f'''
<h2>What works in ASC’s Windows code?</h2><p>The app has a Windows launcher, Windows settings location, UxPlay executable lookup, child-process handling without an extra console, and a Direct3D compatibility output. These code paths are tested by simulation; that does not prove a Windows iPhone stream.</p><h2>Try the source preview</h2><ol><li>Set up Python 3.10 or later with Tk support.</li><li>Follow {link('https://github.com/FDH2/UxPlay#building-uxplay-on-microsoft-windows','UxPlay’s official Windows instructions')} and confirm the receiver works independently.</li><li>{link('/download/','Download and extract the ASC source ZIP')}.</li><li>Run <code>run.bat</code>. Set the UxPlay executable in Settings if ASC cannot find it.</li><li>Use the same Wi-Fi, start ASC, and choose it in the iPhone’s Screen Mirroring control.</li></ol><h2>Is there a one-click Windows download?</h2><p>Not yet. This developer preview still needs a receiver runtime. We will list a Windows installer only after packaging and native device testing are complete.</p><h2>My iPhone cannot find ASC on Windows</h2><p>Check your private-network permissions and the receiver’s firewall guidance. Do not turn the firewall off. See {link('/help/screen-mirroring-not-working/','connection troubleshooting')}.</p><p>{link('/guides/mirror-iphone-to-linux/','Need the currently available Linux installer?')}</p>'''))

pages['/guides/mirror-iphone-to-mac/']=(
'Can You Mirror an iPhone to a Mac? | ASC macOS Guide',
'Compare built-in Mac AirPlay receiving with ASC’s experimental macOS source preview. Find requirements, setup links, and honest release status.',
article('MAC GUIDE · EXPERIMENTAL','Can I mirror my iPhone<br>to a Mac?','Compatible Macs can receive AirPlay using Apple’s own features. ASC is an alternative source preview for people who want its guided receiver interface.',f'''
<h2>Check your Mac’s built-in option first</h2><p>See {link('https://support.apple.com/en-us/102661','Apple’s AirPlay instructions and requirements')}. You may not need another app on supported hardware.</p><h2>Try ASC’s macOS source preview</h2><ol><li>Use Python 3.10 or later with working Tk support.</li><li>Set up and test UxPlay using {link('https://github.com/FDH2/UxPlay#building-uxplay-on-macos-intel-x86_64-and-apple-silicon-macs','the official macOS receiver guide')}.</li><li>{link('/download/','Extract the ASC source ZIP')} and run <code>./run.command</code> from Terminal.</li><li>Start ASC, then select its receiver in the iPhone’s Screen Mirroring control.</li></ol><h2>What has changed for macOS?</h2><p>ASC uses the Mac Application Support directory, looks for UxPlay in common package-manager locations, and avoids forcing Linux’s X11 video output. A saved Linux compatibility preference selects a Mac output on macOS instead.</p><h2>Can I download a signed Mac app?</h2><p>Not yet. There is no signed or notarized ASC app bundle in this release, and no manual Mac-to-iPhone stream has been validated for ASC. The source preview is intended for technical testing.</p><p>{link('/faq/','More screen mirroring questions')}</p>'''))

pages['/help/screen-mirroring-not-working/']=(
'iPhone Screen Mirroring Not Working on Your Laptop? | ASC Help',
'Fix ASC discovery, AirPlay code, and missing video problems. Clear checks for the same Wi-Fi, receiver status, media components, and Linux video output.',
article('CONNECTION HELP','Find the step<br>that needs a hand.','Start with what you see. A receiver that is running is not the same as a confirmed video stream.',f'''
<h2>ASC is missing from the iPhone’s list</h2><p>Start ASC first. Check that both devices are on the same local network. Guest networks, VPNs, or client isolation can prevent discovery. Use Help, Check now for missing components. Confirm the receiver is allowed on your private network; do not disable your firewall.</p><h2>The iPhone asks for an AirPlay password or code</h2><p>In ASC, continue to the last guide step and select Show code. Enter that four-digit code on the iPhone. It is not your Apple account password. If you restarted the receiver, use the new code.</p><h2>The iPhone says Screen Mirroring, but I see no screen</h2><p>Look for a separate video window. Stop mirroring on the iPhone, then reconnect. On Linux, enable Compatibility video under Settings, More settings, save, stop, and restart the receiver. Run the component check to inspect decoders. If you are on Windows or macOS, remember that ASC support is experimental and first verify UxPlay by itself.</p><h2>USB trust succeeded, but there is still no video</h2><p>USB trust is a separate setup step. This ASC release does not mirror video over USB. Choose the Wi-Fi guide and use the iPhone’s Screen Mirroring control.</p><h2>What do the status labels mean?</h2><ul><li><strong>Waiting for device:</strong> the receiver process is running.</li><li><strong>Device connected:</strong> the engine reported a connection request.</li><li><strong>Video received:</strong> the engine reported starting its video pipeline.</li></ul><p>These log events cannot independently confirm that every frame is displayed.</p><h2>Still stuck?</h2><p>{link(REPO+'/issues/new/choose','Report an issue')} with your ASC, operating system, receiver, and iOS versions, plus the steps that failed. Remove pairing codes and device identifiers before sharing logs.</p>'''))

pages['/faq/']=(
'iPhone to Laptop Screen Mirroring Questions | ASC FAQ',
'Answers about free iPhone screen mirroring, Linux, Windows, Mac, AirPlay codes, Wi-Fi, USB, privacy, and ASC’s open-source license.',
article('COMMON QUESTIONS','Straight answers.<br>Less guesswork.','What ASC does, what you need, and what is still being built.',faq_markup(FAQ)+f'<p class="related">Read the {link("/download/","download and platform status")} or {link("/help/screen-mirroring-not-working/","troubleshooting guide")}.</p>'))

pages['/privacy/']=(
'Privacy and Open Source | ASC Screen Mirroring',
'ASC has no app telemetry, account, or cloud relay. Learn about local mirroring, settings, exported logs, website hosting, and third-party components.',
article('PRIVACY','Local sharing.<br>Clear boundaries.','No ASC account. No app analytics. No ASC cloud relay for your mirrored screen.',f'''
<h2>The desktop app</h2><p>ASC stores your preferences on your computer. Mirroring is received on the local network through UxPlay. ASC does not upload your screen to its website or collect app telemetry.</p><h2>Logs and pairing</h2><p>The app keeps recent connection messages in memory. You can export them yourself. Logs can include codes and device details; review them before posting. The optional USB assistant uses system pairing tools after you start it, and those tools manage pairing records.</p><h2>This website</h2><p>The website has no added analytics, advertising scripts, contact forms, or ASC accounts. The hosting provider and download/repository providers may process normal request metadata under their own policies. This statement does not promise that infrastructure providers keep no access logs.</p><h2>Open source</h2><p>ASC uses GPL-3.0-only. UxPlay and installed media components retain their own licenses. {link(REPO+'/blob/main/LICENSE','Read the ASC license')} or {link(REPO,'inspect the code')}.</p><h2>Independent project</h2><p>ASC is not affiliated with or endorsed by Apple. iPhone, iPad, Mac, and AirPlay are Apple product names. The ASC name and logo are not claimed to be trademark-cleared.</p>'''))

nav='<a href="/download/">Download</a><a href="/guides/mirror-iphone-to-linux/">Guides</a><a href="/faq/">Questions</a>'+link(REPO,'GitHub','nav-source')
for path,(title,description,body) in pages.items():
 canonical=URL+path
 graph=[{'@type':'WebSite','@id':URL+'/#website','url':URL+'/','name':'ASC Screen Mirroring'}, {'@type':'WebPage','@id':canonical+'#page','url':canonical,'name':title,'description':description,'isPartOf':{'@id':URL+'/#website'}}]
 if path=='/':
  graph.append({'@type':'SoftwareApplication','name':'ASC Screen Mirroring','applicationCategory':'MultimediaApplication','operatingSystem':'Linux','softwareVersion':VERSION,'license':REPO+'/blob/main/LICENSE','isAccessibleForFree':True,'offers':{'@type':'Offer','price':'0','priceCurrency':'USD'},'downloadUrl':URL+'/download/','url':URL+'/','screenshot':URL+'/assets/asc-desktop.png','description':'Free, open-source iPhone and iPad mirroring companion. Linux public preview; Windows and macOS source support is experimental.'})
 schema=json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False).replace('<','\\u003c')
 document=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><meta name="description" content="{html.escape(description,quote=True)}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#14203b"><link rel="canonical" href="{canonical}"><link rel="icon" type="image/svg+xml" href="/assets/asc-mark.svg"><link rel="stylesheet" href="/assets/style.css"><meta property="og:type" content="website"><meta property="og:title" content="{html.escape(title,quote=True)}"><meta property="og:description" content="{html.escape(description,quote=True)}"><meta property="og:url" content="{canonical}"><meta property="og:site_name" content="ASC Screen Mirroring"><meta property="og:image" content="{URL}/assets/asc-desktop.png"><meta name="twitter:card" content="summary_large_image"><script type="application/ld+json">{schema}</script></head><body><a class="skip" href="#main">Skip to content</a><header class="site-header"><a class="brand" href="/" aria-label="ASC home"><img src="/assets/asc-mark.svg" alt="" width="42" height="42"><span>ASC<small>SCREEN MIRRORING</small></span></a><nav aria-label="Main navigation">{nav}</nav></header><main id="main">{body}</main><footer class="site-footer"><div><a class="brand" href="/"><img src="/assets/asc-mark.svg" alt="" width="36" height="36"><span>ASC</span></a><p>Screen mirroring, simply.<br>Free software, under GPLv3.</p></div><div><a href="/download/">Downloads &amp; status</a><a href="/guides/mirror-iphone-to-linux/">Linux</a><a href="/guides/mirror-iphone-to-windows/">Windows</a><a href="/guides/mirror-iphone-to-mac/">macOS</a></div><div><a href="/help/screen-mirroring-not-working/">Connection help</a><a href="/faq/">Questions</a><a href="/privacy/">Privacy &amp; license</a><a href="{REPO}">Source on GitHub</a></div><p class="footer-note">Independent project. Not affiliated with Apple.<br>Linux public preview. Windows &amp; macOS source previews are experimental.</p></footer></body></html>'''
 target=OUT/path.lstrip('/')/'index.html'
 target.parent.mkdir(parents=True,exist_ok=True)
 target.write_text(document)
(OUT/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n')
(OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{URL}{path}</loc><lastmod>{date.today().isoformat()}</lastmod></url>' for path in pages)+'</urlset>')
print(f'Built {len(pages)} pages, downloads, checksums, metadata, sitemap, and robots.txt at {OUT}')
