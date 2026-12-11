#!/bin/sh
set -eu

PERSIST_DIR="${VPN_PACK_PERSIST_DIR:-/persistent/vpn-pack}"
PERSIST_SYSTEMD_DIR="${PERSIST_DIR}/systemd"
PERSIST_HTTP_CONF="${PERSIST_DIR}/http/shared-runnable-vpnpack.conf"
PERSIST_ENV_FILE="${PERSIST_DIR}/relink.env"

SYSTEMD_DIR="${VPN_PACK_SYSTEMD_DIR:-/etc/systemd/system}"
USR_LOCAL_BIN="${VPN_PACK_USR_LOCAL_BIN:-/usr/local/bin}"
HTTP_CONF_DIR="${VPN_PACK_HTTP_CONF_DIR:-/data/unifi-core/config/http}"
HTTP_CONF_PATH="${HTTP_CONF_DIR}/shared-runnable-vpnpack.conf"
SYSTEMCTL="${VPN_PACK_SYSTEMCTL:-systemctl}"

UNITS="tailscaled.service vpn-pack-manager.service vpn-pack-manager.socket"

needs_relink=0

for unit in ${UNITS}; do
	if [ ! -f "${SYSTEMD_DIR}/${unit}" ]; then
		needs_relink=1
	fi
done

if [ ! -L "${USR_LOCAL_BIN}/tailscale" ] || [ ! -x "${USR_LOCAL_BIN}/tailscale" ]; then
	needs_relink=1
fi

if [ ! -L "${USR_LOCAL_BIN}/tailscaled" ] || [ ! -x "${USR_LOCAL_BIN}/tailscaled" ]; then
	needs_relink=1
fi

if [ -f "${PERSIST_HTTP_CONF}" ] && [ ! -f "${HTTP_CONF_PATH}" ]; then
	needs_relink=1
fi

if [ "${needs_relink}" -eq 0 ]; then
	exit 0
fi

if [ -f "${PERSIST_ENV_FILE}" ]; then
	# shellcheck disable=SC1090
	. "${PERSIST_ENV_FILE}"
fi

resolve_bin() {
	configured="$1"
	name="$2"
	if [ -n "${configured}" ] && [ -x "${configured}" ]; then
		printf '%s\n' "${configured}"
		return 0
	fi
	for candidate in \
		"${PERSIST_DIR}/bin/${name}" \
		"/data/vpn-pack/bin/${name}" \
		"/data/vpn-pack/${name}" \
		"/data/tailscale/${name}"
	do
		if [ -x "${candidate}" ]; then
			printf '%s\n' "${candidate}"
			return 0
		fi
	done
	return 1
}

for unit in ${UNITS}; do
	src="${PERSIST_SYSTEMD_DIR}/${unit}"
	if [ ! -f "${src}" ]; then
		printf 'vpn-pack-relink: missing persisted unit: %s\n' "${src}" >&2
		exit 1
	fi
done

TAILSCALE_BIN="$(resolve_bin "${TAILSCALE_BIN:-}" tailscale)" || {
	printf 'vpn-pack-relink: unable to locate executable tailscale binary\n' >&2
	exit 1
}

TAILSCALED_BIN="$(resolve_bin "${TAILSCALED_BIN:-}" tailscaled)" || {
	printf 'vpn-pack-relink: unable to locate executable tailscaled binary\n' >&2
	exit 1
}

mkdir -p "${SYSTEMD_DIR}" "${USR_LOCAL_BIN}"

for unit in ${UNITS}; do
	src="${PERSIST_SYSTEMD_DIR}/${unit}"
	dst="${SYSTEMD_DIR}/${unit}"
	if [ ! -f "${dst}" ]; then
		cp -f "${src}" "${dst}"
		chmod 0644 "${dst}"
	fi
done

if [ ! -L "${USR_LOCAL_BIN}/tailscale" ] || [ ! -x "${USR_LOCAL_BIN}/tailscale" ]; then
	ln -sfn "${TAILSCALE_BIN}" "${USR_LOCAL_BIN}/tailscale"
fi

if [ ! -L "${USR_LOCAL_BIN}/tailscaled" ] || [ ! -x "${USR_LOCAL_BIN}/tailscaled" ]; then
	ln -sfn "${TAILSCALED_BIN}" "${USR_LOCAL_BIN}/tailscaled"
fi

if [ -f "${PERSIST_HTTP_CONF}" ] && [ ! -f "${HTTP_CONF_PATH}" ]; then
	mkdir -p "${HTTP_CONF_DIR}"
	cp -f "${PERSIST_HTTP_CONF}" "${HTTP_CONF_PATH}"
	chmod 0640 "${HTTP_CONF_PATH}"
fi

"${SYSTEMCTL}" daemon-reload
"${SYSTEMCTL}" enable --now tailscaled.service
"${SYSTEMCTL}" enable --now vpn-pack-manager.socket
"${SYSTEMCTL}" enable --now vpn-pack-manager.service
