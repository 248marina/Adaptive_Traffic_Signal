import { Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import Comparison from "./pages/Comparison";
import DataPage from "./pages/Data";
import Explainability from "./pages/Explainability";
import Learning from "./pages/Learning";
import Overview from "./pages/Overview";
import Significance from "./pages/Significance";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Overview />} />
        <Route path="/comparison" element={<Comparison />} />
        <Route path="/significance" element={<Significance />} />
        <Route path="/learning" element={<Learning />} />
        <Route path="/explainability" element={<Explainability />} />
        <Route path="/data" element={<DataPage />} />
        <Route path="*" element={<Overview />} />
      </Route>
    </Routes>
  );
}
