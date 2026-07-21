import "../../styles/sidebar.css";
import { NavLink } from "react-router-dom";

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <nav>
        <NavLink to="/">Dashboard</NavLink>

        <NavLink to="/map">Map</NavLink>

        <NavLink to="/search">Search</NavLink>

        <NavLink to="/predict">Predict</NavLink>
        <NavLink to="/causes">Cause Breakdown</NavLink>
      </nav>
    </aside>
  );
}