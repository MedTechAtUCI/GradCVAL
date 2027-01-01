import { useNavigate } from "react-router-dom";
import { Button } from "medtech-ui"
import "./GamePage.css"

export default function GamePage() {
  const navigate = useNavigate();
  return (
    <div className="game-page">
      <img src="/GradCVAL Assets/GradCVAL - Question Prompt.png" alt="question" className="question" />
      <img src="/GradCVAL Assets/GradCVAL - Name Card (All).png" alt="names" className="name-cards" />
      <img src="/GradCVAL Assets/GradCVAL - Characters.png" alt="animals" className="characters-image" />
      <img src="/GradCVAL Assets/Top Grass.png" alt="grass" className="top-grass" />
      <Button onClick={() => navigate("/")} className="back">Back to title</Button>
    </div>
  );
}