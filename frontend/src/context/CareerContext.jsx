import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { careerApi, studentsApi } from "../api/endpoints";
import { useAuth } from "./AuthContext";

const CareerContext = createContext(null);

/**
 * Single source of truth for "which career is this student currently
 * looking at" — read by the persistent header switcher, the Career Hub
 * page, and the dashboard's Next Best Action card alike. Switching career
 * here updates every subscriber immediately, no page reload, no lock-in.
 */
export function CareerProvider({ children }) {
  const { user } = useAuth();
  const [tracks, setTracks] = useState([]);
  const [selectedTrackId, setSelectedTrackId] = useState(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(() => {
    if (user?.role !== "student") {
      setLoading(false);
      return;
    }
    setLoading(true);
    Promise.all([careerApi.tracks(), studentsApi.myProfile()])
      .then(([tracksRes, profileRes]) => {
        setTracks(tracksRes.data);
        setSelectedTrackId(profileRes.data?.profile?.career_goal_track_id || null);
      })
      .finally(() => setLoading(false));
  }, [user?.role]);

  useEffect(() => {
    refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.id]);

  const switchCareer = useCallback(async (trackId) => {
    await careerApi.selectGoal(trackId);
    setSelectedTrackId(trackId);
  }, []);

  const selectedTrack = tracks.find((t) => t.id === selectedTrackId) || null;

  return (
    <CareerContext.Provider value={{ tracks, selectedTrackId, selectedTrack, switchCareer, refresh, loading }}>
      {children}
    </CareerContext.Provider>
  );
}

export function useCareer() {
  const ctx = useContext(CareerContext);
  if (!ctx) throw new Error("useCareer must be used within CareerProvider");
  return ctx;
}
