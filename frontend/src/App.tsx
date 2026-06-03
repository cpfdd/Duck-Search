import DuckAdminPage from "./pages/DuckAdminPage";
import FaqPage from "./pages/FaqPage";
import PublicDuckPage from "./pages/PublicDuckPage";
import StoryPage from "./pages/StoryPage";
import SubmitCluePage from "./pages/SubmitCluePage";

export default function App() {
  const pathname = window.location.pathname;

  if (pathname.startsWith("/duck-admin-2026")) {
    return <DuckAdminPage />;
  }

  if (pathname.startsWith("/story")) {
    return <StoryPage />;
  }

  if (pathname.startsWith("/faq")) {
    return <FaqPage />;
  }

  if (pathname.startsWith("/submit")) {
    return <SubmitCluePage />;
  }

  return <PublicDuckPage />;
}
