import { driver } from "driver.js";
import "driver.js/dist/driver.css";

export const startTour = (t) => {
    const driverObj = driver({
        showProgress: true,
        steps: [
            { element: '#tour-welcome', popover: { title: t('dashboard_title'), description: 'Welcome to your new AI-powered command center. Let us show you around.', side: "bottom", align: 'start' } },
            { element: '#tour-stats', popover: { title: t('system_insights'), description: 'Here are your realtime financial KPIs.', side: "bottom" } },
            { element: '#tour-chart', popover: { title: t('demand_intel'), description: 'This is the brain. The Area Chart shows the AI Confidence Interval for future sales.', side: "top" } },
            { element: '#tour-actions', popover: { title: t('rec_actions'), description: 'Actionable insights. The AI tells you exactly what to buy and when.', side: "left" } },
            { element: '#tour-po-btn', popover: { title: t('generate_po'), description: 'One click to generate a full Purchase Order with AI negotiation tips.', side: "left" } },
            { element: '#tour-upload', popover: { title: 'Data Upload', description: 'Drag and drop your sales CSV here to retrain the model.', side: "bottom" } },
        ]
    });

    driverObj.drive();
};
