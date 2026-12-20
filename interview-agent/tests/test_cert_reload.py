"""Exercise the deployed certificate check without touching Docker or a real domain."""

import os
import shutil
import socket
import ssl
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"
CHECK = DEPLOY / "nginx" / "check-certificate.sh"
DOMAIN = "interview.test"


class CertificateReloadTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.calls = self.root / "calls"
        self.calls.touch()
        self.env = {
            **os.environ,
            "PATH": f"{self.root}:{os.environ['PATH']}",
            "SSL_CERT_FILE": str(self.root / "roots"),
        }
        self.env["TEST_OPENSSL"] = shutil.which("openssl")
        for name in ("old", "new", "other"):
            domain = "other.test" if name == "other" else DOMAIN
            subprocess.run(
                [
                    "openssl",
                    "req",
                    "-x509",
                    "-newkey",
                    "ec",
                    "-pkeyopt",
                    "ec_paramgen_curve:prime256v1",
                    "-nodes",
                    "-days",
                    "1",
                    "-subj",
                    f"/CN={domain}",
                    "-addext",
                    f"subjectAltName=DNS:{domain}",
                    "-keyout",
                    f"{name}.key",
                    "-out",
                    name,
                ],
                cwd=self.root,
                check=True,
                capture_output=True,
            )
        (self.root / "roots").write_bytes((self.root / "new").read_bytes() + (self.root / "other").read_bytes())
        (self.root / "mounted").symlink_to("new")
        (self.root / "served").write_bytes((self.root / "old").read_bytes())
        self.stub(
            "docker",
            """
test "$1 $2" = "exec interview-agent-nginx" || exit 10
shift 2
case "$*" in
    "cat /etc/nginx/nginx.conf") echo "    ssl_certificate /etc/letsencrypt/live/${TEST_DOMAIN:-interview.test}/fullchain.pem;" ;;
    "cat /etc/letsencrypt/live/interview.test/fullchain.pem") cat mounted ;;
    "nginx -t") echo test >>calls; test ! -f invalid ;;
    "nginx -s reload")
        echo reload >>calls
        test ! -f failed || exit 11
        if test ! -f stale; then cp mounted served; fi ;;
    *) exit 12 ;;
esac
""",
        )
        self.stub(
            "openssl",
            """
if test "$1" != s_client; then exec "$TEST_OPENSSL" "$@"; fi
case "$*" in *"-connect 127.0.0.1:443 -servername interview.test"*) ;; *) exit 13 ;; esac
test ! -f disconnected || exit 14
cat served
case "$*" in
    *"-verify_return_error -verify_hostname interview.test"*) test ! -f untrusted ;;
esac
""",
        )
        self.stub("sleep", "exit 0")

    def stub(self, command, body):
        script = self.root / command
        script.write_text("#!/bin/sh\nset -eu\n" + body + "\n")
        script.chmod(0o700)

    def check_cert(self, success=True):
        result = subprocess.run(
            ["bash", str(CHECK)],
            cwd=self.root,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return self.calls.read_text().splitlines()

    def test_rotate_once_then_noop(self):
        self.assertEqual(self.check_cert(), ["test", "reload"])
        self.assertEqual(self.check_cert(), ["test", "reload"])

    def test_bad_config_preserves_current_certificate_and_retries(self):
        (self.root / "invalid").touch()
        self.assertEqual(self.check_cert(False), ["test"])
        (self.root / "invalid").unlink()
        self.assertEqual(self.check_cert(), ["test", "test", "reload"])

    def test_failed_signal_or_unchanged_handshake_retries_next_run(self):
        for failure in ("failed", "stale"):
            (self.root / failure).touch()
            self.check_cert(False)
            (self.root / failure).unlink()
        self.assertEqual(self.check_cert(), ["test", "reload"] * 3)

    def test_invalid_chain_or_domain_never_reloads(self):
        for target in ("missing", "other", "old", "calls"):
            (self.root / "mounted").unlink()
            (self.root / "mounted").symlink_to(target)
            self.assertEqual(self.check_cert(False), [])
        self.env["TEST_DOMAIN"] = "../invalid"
        self.assertEqual(self.check_cert(False), [])

    def test_matching_leaf_does_not_mask_chain_errors(self):
        shutil.copy(self.root / "mounted", self.root / "served")
        (self.root / "untrusted").touch()
        self.check_cert(False)
        (self.root / "untrusted").unlink()
        self.check_cert()

    def test_failed_probe_never_reloads(self):
        (self.root / "disconnected").touch()
        self.assertEqual(self.check_cert(False), [])

    def test_installer_sets_up_repeating_check_and_verifies_immediately(self):
        self.stub("install", """test -s "$4" && echo "install $4 $5" >>calls""")
        self.stub("systemctl", 'echo "$*" >>calls')
        self.stub("docker", 'echo "$*" >>calls; echo true')
        result = subprocess.run(
            ["bash", str(DEPLOY / "install-cert-reload.sh")],
            cwd=self.root,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.calls.read_text()
        self.assertIn("/usr/local/libexec/wenli-cert-reload", calls)
        self.assertIn("/etc/systemd/system/wenli-cert-reload.service", calls)
        self.assertIn("/etc/systemd/system/wenli-cert-reload.timer", calls)
        self.assertIn("daemon-reload", calls)
        self.assertIn("update --restart unless-stopped interview-agent-certbot", calls)
        self.assertIn("enable --now wenli-cert-reload.timer", calls)
        self.assertIn("start wenli-cert-reload.service", calls)
        self.assertIn("OnUnitActiveSec=5min", (DEPLOY / "nginx/wenli-cert-reload.timer").read_text())
        self.assertIn(
            "ExecStart=/bin/bash /usr/local/libexec/wenli-cert-reload",
            (DEPLOY / "nginx/wenli-cert-reload.service").read_text(),
        )

    def test_first_issue_activates_https_before_installing_timer(self):
        deploy = (DEPLOY / "deploy.sh").read_text()
        final = deploy[deploy.rindex("docker compose up -d") :]
        self.assertLess(final.index("nginx nginx -t"), final.index("nginx nginx -s reload"))
        self.assertLess(final.index("nginx nginx -s reload"), final.index("install-cert-reload.sh"))

    def test_missing_renewal_container_aborts_install(self):
        for name in ("install", "systemctl"):
            self.stub(name, 'echo "unexpected" >>calls')
        self.stub("docker", 'case "$*" in *-nginx) echo true ;; *) echo false ;; esac')
        result = subprocess.run(
            ["bash", str(DEPLOY / "install-cert-reload.sh")],
            cwd=self.root,
            env=self.env,
            capture_output=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"interview-agent-certbot", result.stderr)
        self.assertEqual(self.calls.read_text(), "")

    def test_renewal_loop_survives_host_reboot(self):
        certbot = (DEPLOY / "docker-compose.yml").read_text().split("  certbot:\n", 1)[1]
        self.assertIn("restart: unless-stopped", certbot)

    @unittest.skipUnless(shutil.which("nginx"), "optional: needs a local nginx executable")
    def test_real_nginx_rotation_on_loopback(self):
        """Use real nginx and OpenSSL, substituting only the container and port."""
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        self.env["TEST_PORT"] = str(port)
        self.stub(
            "openssl",
            """
if test "$1" = s_client; then
    shift 3
    exec "$TEST_OPENSSL" s_client -connect "127.0.0.1:$TEST_PORT" "$@"
fi
exec "$TEST_OPENSSL" "$@"
""",
        )
        self.stub(
            "docker",
            """
test "$1 $2" = "exec interview-agent-nginx" || exit 10
shift 2
case "$*" in
    "cat /etc/nginx/nginx.conf") echo 'ssl_certificate /etc/letsencrypt/live/interview.test/fullchain.pem;' ;;
    "cat /etc/letsencrypt/live/interview.test/fullchain.pem") cat mounted ;;
    "nginx -t"|"nginx -s reload")
        echo "$*" >>calls
        shift
        exec nginx -p "$PWD/" -c nginx.conf -e stderr "$@" ;;
    *) exit 12 ;;
esac
""",
        )
        (self.root / "sleep").unlink()
        (self.root / "mounted").unlink()
        (self.root / "mounted").symlink_to("old")
        (self.root / "mounted.key").symlink_to("old.key")
        (self.root / "nginx.conf").write_text(f"""
pid nginx.pid;
error_log error.log;
events {{}}
http {{
    access_log off;
    client_body_temp_path body;
    proxy_temp_path proxy;
    fastcgi_temp_path fastcgi;
    uwsgi_temp_path uwsgi;
    scgi_temp_path scgi;
    server {{
        listen 127.0.0.1:{port} ssl;
        ssl_certificate mounted;
        ssl_certificate_key mounted.key;
        return 200;
    }}
}}
""")

        def peer():
            return ssl.get_server_certificate(("127.0.0.1", port), timeout=2).strip()

        server = subprocess.Popen(
            ["nginx", "-p", f"{self.root}/", "-c", "nginx.conf", "-e", "stderr", "-g", "daemon off;"],
            cwd=self.root,
        )
        try:
            for _ in range(40):
                try:
                    self.assertEqual(peer(), (self.root / "old").read_text().strip())
                    break
                except ConnectionRefusedError:
                    time.sleep(0.05)
            else:
                self.fail("loopback nginx failed to start")
            (self.root / "mounted").unlink()
            (self.root / "mounted").symlink_to("new")
            self.assertEqual(self.check_cert(False), ["nginx -t"])
            self.assertEqual(peer(), (self.root / "old").read_text().strip())
            (self.root / "mounted.key").unlink()
            (self.root / "mounted.key").symlink_to("new.key")
            self.check_cert()
            self.assertEqual(peer(), (self.root / "new").read_text().strip())
            self.assertEqual(self.check_cert(), ["nginx -t", "nginx -t", "nginx -s reload"])
        finally:
            server.terminate()
            server.wait(timeout=5)
