import { Button } from "medtech-ui";
import { useNavigate } from "react-router-dom";
import "./SignInModal.css"

interface SignInPopupProps {
    onClose: () => void;
}

export default function SignInModal({ onClose }: SignInPopupProps) {
    const navigate = useNavigate()
    return(
        <div className="sign-in-overlay" onClick={onClose}>
            <div className="popup-box" onClick={(e) => e.stopPropagation()}>
                <button className="close-button" onClick={onClose}>
                    X
                </button>

                <h1>Sign In</h1>

                <form onSubmit={(e) => e.preventDefault()}>
                    <input type="email" placeholder="Email" required />
                    <input type="password" placeholder="Password" required />
                    <Button variant="primary" type="submit" onClick={() => navigate("/game")}>Sign In</Button>
                </form>
            </div>
        </div>
    );
}