# Port Sentinel

A multi-threaded TCP port scanner in Python, with a Flask web interface and a terminal version. It finds open TCP ports, grabs service banners (SSH, FTP, SMTP, HTTP), reads TLS certificate details, and exports results to CSV, Excel, PDF or JSON.

I built it as my final-year project for the BSc (Hons) in Cybersecurity and Digital Forensics at Kingston University (2025). It is a learning project about how scanning works, not a replacement for nmap.

> Only scan systems you own or have written permission to test.

## Screenshots

![Web interface showing ports 135 and 445 open on 127.0.0.1](docs/screenshots/01-web-results.png)
*Results of a localhost scan in the web interface.*

![Web interface with the progress bar and log view during a scan](docs/screenshots/02-scan-progress.png)
*A scan in progress, with the live log and stop button.*

![Export dialog offering CSV, Excel and PDF](docs/screenshots/03.1-export.png)
*Choosing an export format.*

![PDF report listing the open ports on 127.0.0.1](docs/screenshots/03.2-export.png)
*The exported PDF report.*

![Web interface log view after a completed scan](docs/screenshots/04-log-view.png)
*The log view after a completed scan.*

![Terminal version scanning 127.0.0.1](docs/screenshots/05-terminal-scan.png)
*The terminal version scanning ports on localhost.*

## Features

- TCP connect scanning with a configurable thread pool and timeout
- Port ranges such as `22,80,443,8000-8100`
- Banner grabbing for SSH, FTP and SMTP, plus HTTP `HEAD` requests for server headers
- TLS certificate details (issuer, subject, validity) on HTTPS ports
- Live progress, logs and a stop button in the web interface
- Export to CSV, Excel (`.xlsx`), PDF or JSON

## Install

Requires Python 3.11 or newer.

```bash
git clone https://github.com/KEVDEV200/port-sentinel.git
cd port-sentinel
pip install -r requirements.txt
```

## Usage

**Web interface**

```bash
python main.py
```

Then open http://127.0.0.1:5000. The server listens on your own computer only.

**Terminal version**

```bash
cd scanner_tool
python main.py -t 127.0.0.1 -p 1-1024 -n 20
```

Run it with no arguments for an interactive prompt.
See the [terminal screenshot](docs/screenshots/05-terminal-scan.png).

## How it works

1. **TCP connect scan.** For each port, the scanner calls `socket.connect_ex()`. A return value of `0` means the three-way handshake completed, so the port is open.
2. **Concurrency.** Scanning is I/O-bound: most of the time is spent waiting for replies. `ThreadPoolExecutor` runs many probes at once, so 1,000 ports take seconds instead of up to 1,000 seconds at a 1-second timeout. The thread count is capped at twice the CPU thread count.
3. **Banner grabbing.** On open ports, it reads the greeting that SSH, FTP and SMTP servers send, and sends a `HEAD` request to web ports.
4. **Web interface.** Flask runs each scan in a background thread. The browser polls `/api/scan/<id>/status` for progress and results.
5. **Export.** Results are flattened into rows for CSV, Excel and PDF, or saved as structured JSON.

```text
port-sentinel/
├── main.py                        # starts the web interface
├── scanner_tool/
│   ├── scanner_engine.py          # TCP connect scan, banner and TLS grabbing
│   ├── threading_module.py        # thread pool and cancellation
│   ├── data_export_layer.py       # CSV / Excel / PDF / JSON export
│   ├── flask_web_interface.py     # Flask routes and scan jobs
│   ├── main.py                    # terminal version (rich)
│   ├── templates/  static/        # web interface
└── docs/                          # system design, test plan, diagrams
```

The `docs/` folder has the system design, test plan, and class and sequence diagrams from the project.

## What a defender sees

A connect scan completes a full handshake on every open port, so it is noisy and easy to detect:

- Firewall and IDS logs show one source IP touching many destination ports in a short time.
- Services such as SSH log each connection; on Windows, Sysmon records network connections.
- A SIEM rule such as "one source, more than 20 distinct ports in 60 seconds" catches it.

Next, I'm using it in a Wazuh home lab to generate scan activity and practise detecting it.
<!-- TODO (Kevin): link the Wazuh repo here once it's public -->

## Limitations

- TCP connect scan only. Experimental SYN, FIN, NULL, Xmas, ACK and UDP modes were removed because they didn't work correctly (raw TCP sockets are blocked on Windows).
- IPv4 only, one target at a time.
- Service names come from a built-in list of common ports.
- The Flask development server is for local use only. Don't expose it to a network.

## Roadmap

- [ ] Real SYN scanning with Scapy (Linux, admin rights)
- [ ] Scan a CIDR range (e.g. `192.168.56.0/24`)
- [ ] Unit tests for the port parser and export layer

## License

MIT
