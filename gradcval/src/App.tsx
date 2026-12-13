import { Routes, Route } from "react-router-dom";

import TitlePage from './pages/TitlePage';
import GamePage from './pages/GamePage';



export default function App() {
  return (
      <Routes>
        <Route path="/" element={<TitlePage />} />
        <Route path="/game" element={<GamePage />} />
      </Routes>
    
  );
}

// track what they put, correct answer, if it is correct