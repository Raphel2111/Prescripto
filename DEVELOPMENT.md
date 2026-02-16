# 👨‍💻 Guía de Desarrollo: PrescriptoAI

¡Bienvenido al modo desarrollador! Esta guía te explica cómo trabajar en el proyecto ahora que está profesionalizado con Docker.

## 1. Arrancar el Entorno
Olvídate de abrir 3 terminales. Ahora todo se controla desde una sola:

```bash
# Iniciar todo (Base de datos + Backend + Frontend)
docker-compose up
```
*   La web estará en: `http://localhost`
*   La API estará en: `http://localhost:8000`

## 2. Editar Código (Hot Reloading) 🔥
El proyecto está configurado con "Volúmenes". Esto significa que **puedes editar los archivos en tu Windows y los cambios se aplican al instante** dentro de Docker.

### Backend (Python)
*   Edita cualquier archivo en `backend/app/`.
*   Guardas (`Ctrl+S`).
*   Docker detectará el cambio y reiniciará el servidor automáticamente.
*   *Nota: Si el cambio es muy grande y se rompe, verás el error en la terminal donde lanzaste el `docker-compose`.*

### Frontend (React)
*   Edita archivos en `frontend_v2/src/`.
*   Guardas.
*   El navegador se recargará solo con los cambios.

## 3. Instalar Nuevas Librerías 📦
Si necesitas añadir algo nuevo (ej: `stripe` para pagos):

1.  Añade el nombre de la librería en `backend/requirements.txt`.
2.  Detén el servidor (`Ctrl+C`).
3.  Reconstruye el contenedor:
    ```bash
    docker-compose up --build
    ```

## 4. Base de Datos (PostgreSQL) 🐘
Si quieres "ver" los datos crudos o hacer consultas SQL manuales:

```bash
# Entrar a la consola de la base de datos
docker-compose exec db psql -U user -d prescripto
```
*   Comandos útiles: `\dt` (ver tablas), `SELECT * FROM users;`.
*   Para salir: `\q`.

## 5. Comandos Útiles

| Acción | Comando |
| :--- | :--- |
| **Ver Logs** | `docker-compose logs -f` (Muestra errores en tiempo real) |
| **Reiniciar solo Backend** | `docker-compose restart backend` (Si se queda pillado) |
| **Limpiar Todo** | `docker-compose down -v` (Borra hasta la base de datos. ¡Cuidado!) |

## Misión Sugerida: Siguientes Pasos 🚀
Si quieres seguir mejorando la app, aquí tienes ideas:
1.  **Pagos**: Integra Stripe en el Backend.
2.  **Email Real**: Conecta SendGrid en `backend/app/services/email.py`.
3.  **Seguridad**: Añade HTTPS usando `Certbot` en el contenedor de Nginx.
