# DOTS-SAP



## Инструкция по развертыванию
0. Все команды выполняются из под sudo
1. Скачать репозиторий в /opt/dots
2. Создать виртуальное окружение dots-sap в /opt/dots/.virtualenvs
3. Установить в виртуальное окружение зависимости:
```bash
source /opt/dots/.virtualenvs/dots-sap/bin/activate
pip install requirements.txt -r
```
4. Создать unit файл со следующим содержимым:
```bash
nano /lib/systemd/system/dots-sap.service
```
```ini
[Unit]
Description=Gunicorn instance of dots-sap

[Service]
WorkingDirectory=/opt/dots/dots-sap
ExecStart=/opt/dots/.virtualenvs/dots-sap/bin/gunicorn \
    -w 4 \
    -b 0.0.0.0:8050 \
    --preload \
    --timeout 300 \
    --keep-alive 5 \
    --max-requests 1000 \
    --max-requests-jitter 100 \
    --error-logfile - \
    --capture-output \
    app:app
Restart=always
RestartSec=3
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```
5. Запустить приложение и включить автозапуск: 
```bash
systemctl enable dots-sap.service
systemctl start dots-sap.service
````