# The PostgreSQL client of the same version as the database, plus what encrypts.
FROM postgres:18-alpine
RUN apk add --no-cache openssl
COPY backup.sh restore-check.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/backup.sh /usr/local/bin/restore-check.sh
USER postgres
