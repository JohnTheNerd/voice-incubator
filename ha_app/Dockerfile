FROM ghcr.io/ohf-voice/app-voice-incubator:0.3.12

WORKDIR /usr/src/voice_incubator
# Reuse the upstream image's native dependencies, models, health check and s6.
RUN mv voice_incubator /tmp/upstream-python
COPY voice_incubator/ ./voice_incubator/
COPY ha_app/ ./ha_app/
COPY defaults/ /usr/share/voice-incubator-defaults/
WORKDIR /

# Keep the upstream s6 service, dynamic ingress port and Supervisor auth.
# Fail at build time if a later base changes its startup command.
RUN set -eu; \
    service=/etc/s6-overlay/s6-rc.d/voice_incubator/run; \
    grep -q '^exec python3 -m voice_incubator ' "$service"; \
    sed -i 's/^exec python3 -m voice_incubator /exec python3 -m ha_app.haos /' "$service"; \
    cd /usr/src/voice_incubator && python3 -c 'from ha_app.app import LocalApp'
