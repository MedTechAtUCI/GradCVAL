import { useNavigate } from "react-router-dom";
import { Button } from "medtech-ui"
import "./GamePage.css"

export default function GamePage() {
  const navigate = useNavigate();
  return (
    <div className="game-page">
      <h1 className="title">Which animal does the food belong to?</h1>
      <Button onClick={() => navigate("/")} className="back">Back to title</Button>
    </div>
  );
}