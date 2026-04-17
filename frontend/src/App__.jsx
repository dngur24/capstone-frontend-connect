import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Login from './pages/Login'
import Dashboard__ from './pages/dashboard__'
import DetectionHistory from './pages/DetectionHistory'
import Alerts from './pages/Alerts'
import Settings from './pages/Settings'
import Layout from './Layout'

function App__() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/dashboard" element={<Layout><Dashboard__ /></Layout>} />
        <Route path="/detection-history" element={<Layout><DetectionHistory /></Layout>} />
        <Route path="/alerts" element={<Layout><Alerts /></Layout>} />
        <Route path="/settings" element={<Layout><Settings /></Layout>} />
      </Routes>
    </BrowserRouter>
  )
}

export default App__