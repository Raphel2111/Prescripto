import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

const resources = {
    en: {
        translation: {
            "dashboard_title": "Prescriptive Analytics Dashboard",
            "reports": "Reports",
            "upgrade": "Upgrade",
            "settings": "Settings",
            "sign_out": "Sign Out",
            "loading": "Loading PrescriptoAI...",
            "anti_waste_title": "Expiration Risk Detected",
            "demand_intel": "Demand Intelligence",
            "rec_actions": "Recommended Actions",
            "generate_po": "Generate Smart Order",
            "connect_store": "Connect Store (BETA)",
            "system_insights": "System Insights",
            "transactions_analyzed": "transactions analyzed",
            "ml_training": "Next ML training scheduled in",
            "tip_automate": "Tip: Automate these actions by upgrading to Pro plan.",
            "total_revenue": "Total Revenue",
            "avg_ticket": "Avg. Ticket",
            "total_transactions": "Total Transactions",
            "best_seller": "Best Seller",
            "po_approved": "Purchase Order Approved!",
            "po_sent": "Email sent to suppliers.",
            "upload_success": "Data uploaded successfully!",
            "upload_failed": "Upload failed"
        }
    },
    es: {
        translation: {
            "dashboard_title": "Panel de Analítica Prescriptiva",
            "reports": "Informes",
            "upgrade": "Mejorar Plan",
            "settings": "Ajustes",
            "sign_out": "Cerrar Sesión",
            "loading": "Cargando PrescriptoAI...",
            "anti_waste_title": "Riesgo de Caducidad Detectado",
            "demand_intel": "Inteligencia de Demanda",
            "rec_actions": "Acciones Recomendadas",
            "generate_po": "Generar Pedido Inteligente",
            "connect_store": "Conectar Tienda (BETA)",
            "system_insights": "Insights del Sistema",
            "transactions_analyzed": "transacciones analizadas",
            "ml_training": "Próximo entrenamiento ML en",
            "tip_automate": "Consejo: Automatiza esto mejorando a Pro.",
            "total_revenue": "Ingresos Totales",
            "avg_ticket": "Ticket Medio",
            "total_transactions": "Transacciones",
            "best_seller": "Producto Top",
            "po_approved": "¡Pedido Aprobado!",
            "po_sent": "Email enviado a proveedores.",
            "upload_success": "¡Datos subidos correctamente!",
            "upload_failed": "Fallo en la subida"
        }
    }
};

i18n
    .use(initReactI18next)
    .init({
        resources,
        lng: "en",
        interpolation: {
            escapeValue: false
        }
    });

export default i18n;
