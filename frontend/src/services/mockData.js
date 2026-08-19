// Mock data for the entire application
// Replace with actual API calls when Django backend is ready

export const mockTargets = [
  { id: 1, name: '192.168.1.10', type: 'IP', status: 'online', lastScan: '10 minutes ago', findings: 4, os: 'Linux', openPorts: [22, 80, 443], risk: 'medium', description: 'Main web server', tags: ['production', 'web'] },
  { id: 2, name: 'example.com', type: 'Domain', status: 'online', lastScan: '1 hour ago', findings: 2, os: 'Unknown', openPorts: [80, 443], risk: 'low', description: 'Main domain', tags: ['web', 'external'] },
  { id: 3, name: '10.0.0.25', type: 'IP', status: 'offline', lastScan: '3 hours ago', findings: 8, os: 'Windows', openPorts: [3389, 445, 139], risk: 'high', description: 'Internal workstation', tags: ['internal', 'windows'] },
  { id: 4, name: 'api.example.com', type: 'Domain', status: 'online', lastScan: '30 minutes ago', findings: 1, os: 'Linux', openPorts: [443, 8080], risk: 'low', description: 'API server', tags: ['api', 'production'] },
  { id: 5, name: '192.168.1.20', type: 'IP', status: 'online', lastScan: '2 hours ago', findings: 6, os: 'Linux', openPorts: [22, 3306, 5432], risk: 'critical', description: 'Database server', tags: ['database', 'critical'] },
  { id: 6, name: '10.0.0.1', type: 'IP', status: 'online', lastScan: '5 minutes ago', findings: 0, os: 'RouterOS', openPorts: [22, 23, 80], risk: 'medium', description: 'Core router', tags: ['network', 'router'] },
];

export const mockScans = [
  { id: 1, target: '192.168.1.10', type: 'Port Scan', status: 'completed', findings: 4, startedAt: '2026-08-14T20:30:00', duration: '2m 14s', progress: 100 },
  { id: 2, target: 'example.com', type: 'DNS Enumeration', status: 'running', findings: 2, startedAt: '2026-08-14T21:40:00', duration: null, progress: 67 },
  { id: 3, target: '10.0.0.25', type: 'Full Scan', status: 'completed', findings: 8, startedAt: '2026-08-14T18:00:00', duration: '14m 32s', progress: 100 },
  { id: 4, target: 'api.example.com', type: 'Service Scan', status: 'failed', findings: 0, startedAt: '2026-08-14T21:00:00', duration: null, progress: 23 },
  { id: 5, target: '192.168.1.20', type: 'Vulnerability Scan', status: 'completed', findings: 6, startedAt: '2026-08-14T19:30:00', duration: '8m 11s', progress: 100 },
  { id: 6, target: '10.0.0.1', type: 'Port Scan', status: 'pending', findings: 0, startedAt: null, duration: null, progress: 0 },
];

export const mockFindings = [
  { id: 1, severity: 'critical', title: 'Exposed MySQL Service', target: '192.168.1.20', port: 3306, service: 'MySQL', detectedAt: '2 hours ago', status: 'open', riskScore: 9.1, description: 'MySQL database service is exposed to the network without authentication restrictions. This allows any host on the network to attempt connections.', evidence: '[INFO] Connecting to 192.168.1.20:3306\n[FOUND] MySQL 8.0.33 - unauthorized access\n[DATA] Server version: 8.0.33-MySQL Community\n[DATA] Protocol: 10\n[WARN] No authentication required from internal network\n[CRITICAL] Database accessible without credentials', impact: 'An attacker with network access could exfiltrate sensitive data, modify database records, or achieve remote code execution via MySQL file operations.', recommendation: '1. Bind MySQL to localhost (127.0.0.1) in my.cnf\n2. Configure firewall rules to restrict port 3306\n3. Enable MySQL authentication and strong passwords\n4. Use SSL/TLS for all database connections\n5. Audit database user permissions' },
  { id: 2, severity: 'high', title: 'Port 445 (SMB) Exposed', target: '10.0.0.25', port: 445, service: 'SMB', detectedAt: '5 hours ago', status: 'open', riskScore: 7.8, description: 'SMB port 445 is exposed on this Windows workstation. Older SMB implementations are vulnerable to various exploits including EternalBlue/WannaCry.', evidence: '[INFO] Scanning 10.0.0.25\n[FOUND] Port 445/tcp OPEN\n[INFO] SMB service detected\n[DATA] SMB Version: SMBv1, SMBv2, SMBv3\n[WARN] SMBv1 enabled - vulnerable to EternalBlue', impact: 'Could allow remote code execution via known SMB exploits, lateral movement within the network, or ransomware deployment.', recommendation: '1. Disable SMBv1 immediately\n2. Apply all Windows security patches\n3. Configure Windows Firewall to block external SMB access\n4. Enable SMB signing' },
  { id: 3, severity: 'high', title: 'Outdated SSL/TLS Version', target: 'example.com', port: 443, service: 'HTTPS', detectedAt: '1 hour ago', status: 'in-review', riskScore: 7.2, description: 'The server supports TLS 1.0 and TLS 1.1 which are deprecated and vulnerable to various attacks.', evidence: '[INFO] Testing SSL/TLS on example.com:443\n[WARN] TLS 1.0 supported\n[WARN] TLS 1.1 supported\n[INFO] TLS 1.2 supported\n[INFO] TLS 1.3 supported\n[CIPHER] Weak ciphers detected: RC4, DES', impact: 'Older TLS versions are vulnerable to BEAST, POODLE, and other downgrade attacks that can decrypt HTTPS traffic.', recommendation: '1. Disable TLS 1.0 and TLS 1.1 in server configuration\n2. Configure only TLS 1.2 and TLS 1.3\n3. Update cipher suites to exclude weak algorithms' },
  { id: 4, severity: 'medium', title: 'Open RDP Port Detected', target: '10.0.0.25', port: 3389, service: 'RDP', detectedAt: '5 hours ago', status: 'open', riskScore: 5.5, description: 'Remote Desktop Protocol (RDP) port is exposed to the network. This is a common target for brute-force attacks.', evidence: '[FOUND] Port 3389/tcp OPEN\n[INFO] RDP service: Microsoft Terminal Services\n[INFO] NLA: Enabled\n[WARN] Accessible from network without VPN', impact: 'Brute-force attacks against RDP credentials, BlueKeep exploit potential if unpatched.', recommendation: '1. Restrict RDP access behind VPN\n2. Enable Network Level Authentication\n3. Use strong, unique passwords\n4. Enable account lockout policies' },
  { id: 5, severity: 'medium', title: 'HTTP Security Headers Missing', target: 'api.example.com', port: 80, service: 'HTTP', detectedAt: '30 minutes ago', status: 'open', riskScore: 4.8, description: 'Multiple important security headers are missing from HTTP responses, leaving the application vulnerable to common web attacks.', evidence: '[INFO] Checking HTTP headers on api.example.com\n[MISSING] X-Frame-Options\n[MISSING] Content-Security-Policy\n[MISSING] X-Content-Type-Options\n[MISSING] Strict-Transport-Security\n[PRESENT] X-XSS-Protection: 0', impact: 'Missing security headers can lead to clickjacking, XSS, MIME type sniffing, and other web-based attacks.', recommendation: '1. Add X-Frame-Options: DENY\n2. Implement Content-Security-Policy\n3. Add X-Content-Type-Options: nosniff\n4. Enable HSTS header' },
  { id: 6, severity: 'low', title: 'SSH Banner Information Disclosure', target: '192.168.1.10', port: 22, service: 'SSH', detectedAt: '10 minutes ago', status: 'resolved', riskScore: 2.1, description: 'The SSH server is disclosing version information in its banner, allowing attackers to identify specific software versions.', evidence: '[FOUND] Port 22/tcp OPEN\n[INFO] SSH-2.0-OpenSSH_7.9p1 Debian-10+deb10u2\n[WARN] Detailed version information exposed in banner', impact: 'Attackers can identify the exact SSH version and search for known vulnerabilities.', recommendation: '1. Configure SSH to hide version details in banner\n2. Set Banner to /etc/issue.net with minimal info\n3. Keep OpenSSH updated to latest version' },
];

export const mockReports = [
  { id: 1, name: 'Weekly Security Assessment', target: '192.168.1.0/24', generatedAt: 'Aug 14, 2026', risk: 'high', summary: 'Critical database exposure found', findings: 18 },
  { id: 2, name: 'API Security Review', target: 'api.example.com', generatedAt: 'Aug 10, 2026', risk: 'medium', summary: 'Missing security headers', findings: 3 },
  { id: 3, name: 'Full Network Scan Report', target: '10.0.0.0/24', generatedAt: 'Aug 7, 2026', risk: 'critical', summary: 'Multiple critical vulnerabilities', findings: 24 },
  { id: 4, name: 'External Surface Assessment', target: 'example.com', generatedAt: 'Aug 1, 2026', risk: 'low', summary: 'Minor SSL configuration issues', findings: 4 },
];

export const mockActivityLogs = [
  { id: 1, time: '21:43:12', type: 'scan_complete', message: 'Scan completed on 192.168.1.10', severity: 'info' },
  { id: 2, time: '21:41:07', type: 'finding_critical', message: 'HIGH finding: Port 445 exposed on 10.0.0.25', severity: 'high' },
  { id: 3, time: '21:38:54', type: 'target_added', message: 'New target added: 10.0.0.15', severity: 'info' },
  { id: 4, time: '21:35:22', type: 'finding_critical', message: 'CRITICAL: MySQL exposed on 192.168.1.20', severity: 'critical' },
  { id: 5, time: '21:32:21', type: 'user_login', message: 'User Admin logged in from 10.0.0.50', severity: 'info' },
  { id: 6, time: '21:28:44', type: 'scan_started', message: 'Full scan started on 10.0.0.25', severity: 'info' },
  { id: 7, time: '21:15:08', type: 'report_generated', message: 'Weekly Assessment Report generated', severity: 'info' },
  { id: 8, time: '21:00:34', type: 'scan_failed', message: 'Scan failed on api.example.com: timeout', severity: 'warning' },
  { id: 9, time: '20:55:12', type: 'finding_medium', message: 'MEDIUM: Missing security headers on api.example.com', severity: 'medium' },
  { id: 10, time: '20:30:01', type: 'scan_complete', message: 'Port scan completed on 192.168.1.10 — 4 findings', severity: 'info' },
];

export const mockDashboardStats = {
  totalTargets: 24,
  targetsChange: 12.5,
  activeScans: 7,
  runningScans: 3,
  totalFindings: 42,
  findingsChange: -8.4,
  criticalThreats: 5,
};

export const mockNetworkData = {
  '1H': Array.from({length: 12}, (_, i) => ({
    time: `${i * 5}m`, incoming: Math.floor(Math.random() * 500 + 200),
    outgoing: Math.floor(Math.random() * 300 + 100), suspicious: Math.floor(Math.random() * 50)
  })),
  '6H': Array.from({length: 12}, (_, i) => ({
    time: `${i * 30}m`, incoming: Math.floor(Math.random() * 800 + 300),
    outgoing: Math.floor(Math.random() * 500 + 200), suspicious: Math.floor(Math.random() * 80)
  })),
  '24H': Array.from({length: 24}, (_, i) => ({
    time: `${i}h`, incoming: Math.floor(Math.random() * 1200 + 400),
    outgoing: Math.floor(Math.random() * 800 + 300), suspicious: Math.floor(Math.random() * 120)
  })),
  '7D': Array.from({length: 7}, (_, i) => ({
    time: `Day ${i + 1}`, incoming: Math.floor(Math.random() * 5000 + 2000),
    outgoing: Math.floor(Math.random() * 3000 + 1000), suspicious: Math.floor(Math.random() * 500)
  })),
  '30D': Array.from({length: 30}, (_, i) => ({
    time: `${i + 1}`, incoming: Math.floor(Math.random() * 8000 + 3000),
    outgoing: Math.floor(Math.random() * 5000 + 2000), suspicious: Math.floor(Math.random() * 800)
  })),
};

export const mockThreatEvents = [
  { region: 'US-EAST', events: 12, lat: 40.7, lng: -74.0, severity: 'high' },
  { region: 'EU-WEST', events: 8, lat: 51.5, lng: -0.1, severity: 'medium' },
  { region: 'ASIA-PACIFIC', events: 17, lat: 35.7, lng: 139.7, severity: 'critical' },
  { region: 'US-WEST', events: 5, lat: 37.8, lng: -122.4, severity: 'low' },
  { region: 'SOUTH-ASIA', events: 11, lat: 19.1, lng: 72.9, severity: 'high' },
];

export const mockNetworkNodes = [
  { id: 'router-01', label: 'ROUTER-01', type: 'router', ip: '10.0.0.1', os: 'RouterOS', ports: [22, 23, 80], risk: 'medium', x: 0, y: 0, z: 0 },
  { id: 'server-01', label: 'SERVER-01', type: 'server', ip: '192.168.1.10', os: 'Linux', ports: [22, 80, 443], risk: 'low', x: 2, y: 1, z: 0 },
  { id: 'server-02', label: 'DB-SERVER', type: 'server', ip: '192.168.1.20', os: 'Linux', ports: [22, 3306, 5432], risk: 'critical', x: -2, y: 1, z: 0 },
  { id: 'workstation-01', label: 'WS-01', type: 'workstation', ip: '10.0.0.25', os: 'Windows', ports: [445, 3389, 139], risk: 'high', x: 1, y: -2, z: 1 },
  { id: 'workstation-02', label: 'WS-02', type: 'workstation', ip: '10.0.0.30', os: 'Windows', ports: [445, 3389], risk: 'medium', x: -1, y: -2, z: 1 },
  { id: 'external-01', label: 'EXT-HOST', type: 'external', ip: '203.0.113.45', os: 'Unknown', ports: [80, 443], risk: 'high', x: 3, y: 0, z: -2 },
  { id: 'suspicious-01', label: 'SUSPICIOUS', type: 'suspicious', ip: '45.33.32.156', os: 'Unknown', ports: [4444], risk: 'critical', x: -3, y: -1, z: -2 },
];

export const mockScanLogs = [
  '[INFO] Initializing scan engine v2.4.1',
  '[INFO] Resolving target: 192.168.1.10',
  '[INFO] Target resolved to 192.168.1.10',
  '[INFO] Starting TCP SYN scan on 65535 ports',
  '[INFO] Scan rate: 1000 packets/second',
  '[FOUND] Port 22/tcp OPEN — ssh',
  '[FOUND] Port 80/tcp OPEN — http',
  '[FOUND] Port 443/tcp OPEN — https',
  '[FOUND] Port 8080/tcp OPEN — http-alt',
  '[INFO] Starting service detection...',
  '[INFO] Port 22: OpenSSH 7.9p1 Debian-10',
  '[INFO] Port 80: Apache httpd 2.4.38',
  '[INFO] Port 443: Apache httpd 2.4.38 (SSL)',
  '[INFO] Port 8080: Apache Tomcat/9.0.31',
  '[WARN] Port 22: SSH banner discloses version',
  '[INFO] Running vulnerability scripts...',
  '[FOUND] CVE-2019-10149: Exim 4.87-4.91 RCE (not applicable)',
  '[INFO] Checking HTTP security headers...',
  '[WARN] Missing: X-Frame-Options header',
  '[INFO] Scan phase 2/3 completed',
];
