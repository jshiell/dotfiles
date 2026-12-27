# The values are kept unexported, so only hass-cli receives them.
hass-cli() {
    [[ -z "$HASS_SERVER$_HASS_SERVER" ]] && _HASS_SERVER="$(op read 'op://private/Home Assistant/api-uri')"
    [[ -z "$HASS_TOKEN$_HASS_TOKEN" ]] && _HASS_TOKEN="$(op read 'op://private/Home Assistant/hass-cli')"

    HASS_SERVER="${HASS_SERVER:-$_HASS_SERVER}" HASS_TOKEN="${HASS_TOKEN:-$_HASS_TOKEN}" command hass-cli "$@"
}
