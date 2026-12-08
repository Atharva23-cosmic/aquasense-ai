import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { AlertsNotifications } from './pages/AlertsNotifications';
import { ModelPerformance } from './pages/ModelPerformance';
import { OverviewDashboard } from './pages/OverviewDashboard';
import { PuneMonitoring } from './pages/PuneMonitoring';
import { SampleHistory } from './pages/SampleHistory';
import { SensorInformation } from './pages/SensorInformation';
import { WaterQualityPrediction } from './pages/WaterQualityPrediction';

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<OverviewDashboard />} />
          <Route path="/predict" element={<WaterQualityPrediction />} />
          <Route path="/pune-monitoring" element={<PuneMonitoring />} />
          <Route path="/history" element={<SampleHistory />} />
          <Route path="/sensors" element={<SensorInformation />} />
          <Route path="/alerts" element={<AlertsNotifications />} />
          <Route path="/model-performance" element={<ModelPerformance />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
};

export default App;
