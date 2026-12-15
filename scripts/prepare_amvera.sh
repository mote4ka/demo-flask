#!/bin/sh
# Подготовить только файлы приложения для загрузки через диалог выбора файлов.
set -eu
cd "$(dirname "$0")/.."
out=$(mktemp -d "${TMPDIR:-/tmp}/demo-flask.XXXXXXXX")
cp app.py business-rules.py history_source.py recommendation.py requirements.txt \
    templates/index.html static/style.css certs/russian_trusted_root_ca_pem.crt \
    loginom/CheckUserId.sql loginom/GetUserHistory.sql loginom/demo.sql "$out/"

# В файловом диалоге все файлы попадают в один каталог.
# Перед запуском Gunicorn восстановим структуру проекта внутри контейнера.
sed 's/^  command: .*/  command: sh start_cloud.sh/' amvera.yml > "$out/amvera.yml"
cat > "$out/start_cloud.sh" <<'SCRIPT'
#!/bin/sh
set -eu
mkdir -p templates static certs loginom
cp index.html templates/
cp style.css static/
cp russian_trusted_root_ca_pem.crt certs/
cp CheckUserId.sql GetUserHistory.sql demo.sql loginom/
SCRIPT
sed -n 's/^  command: /exec /p' amvera.yml >> "$out/start_cloud.sh"
printf '%s\n' "$out"
