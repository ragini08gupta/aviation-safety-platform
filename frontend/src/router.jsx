import { createBrowserRouter } from "react-router-dom";
import Causes from "./pages/Causes/Causes";
import Layout from "./components/layout/Layout";

import Dashboard from "./pages/Dashboard/Dashboard";
import Map from "./pages/Map/Map";
import Search from "./pages/Search/Search";
import Predict from "./pages/Predict/Predict";
import AccidentDetail from "./pages/AccidentDetail/AccidentDetail";

const router = createBrowserRouter([
  {
    path: "/",
    element: <Layout />,

    children: [
      {
        index: true,
        element: <Dashboard />,
      },

      {
        path: "map",
        element: <Map />,
      },

      {
        path: "search",
        element: <Search />,
      },

      {
        path: "predict",
        element: <Predict />,
      },

      {
        path: "accidents/:id",
        element: <AccidentDetail />,
      },
      {
        path:"causes",
        element:<Causes/>
    },
    ],
  },
]);

export default router;