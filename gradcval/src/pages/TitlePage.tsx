import { useNavigate } from "react-router-dom";
import { Button } from "medtech-ui"

export default function TitlePage() {
  const navigate = useNavigate();
  return (
    <div className="scene">
      <h1>GRADCVAL</h1>
      <Button variant = "primary" onClick={() => navigate("/game")}>Start</Button>
    </div>
  );
}