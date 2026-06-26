import { NavLink } from "react-router-dom";

export default function Sidebar() {
  return (
    <aside>
      <nav>
        <NavLink to="/">Dashboard</NavLink>
        <NavLink to="/map">Map</NavLink>
        <NavLink to="/search">Search</NavLink>
        <NavLink to="/predict">Predict</NavLink>
      </nav>
    </aside>
  );
}