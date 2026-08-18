import { useEffect, useState } from "react";
import { Rocket, ExternalLink } from "lucide-react";
import { opportunitiesApi } from "../../api/endpoints";
import { PageHeader, Card, EmptyState } from "../../components/Primitives";
import Loader from "../../components/Loader";

const TYPE_COLORS = {
  internship: "bg-brand-100 text-brand-700",
  hackathon: "bg-gold-100 text-gold-600",
  scholarship: "bg-success-100 text-success-700",
  workshop: "bg-warning-100 text-warning-700",
};

export default function StudentOpportunities() {
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    opportunitiesApi
      .matched()
      .then((res) => setMatches(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Loader full />;

  return (
    <div>
      <PageHeader title="Opportunity Radar" subtitle="Internships, hackathons, and scholarships matched to your branch, semester, and skills." />

      {matches.length === 0 ? (
        <EmptyState icon={Rocket} title="No matches right now" subtitle="Add more skills to your profile to unlock better matches." />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {matches.map(({ opportunity, match_percentage }) => (
            <Card key={opportunity.id}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className={`inline-block rounded-full px-2.5 py-1 text-xs font-medium capitalize ${TYPE_COLORS[opportunity.type]}`}>
                    {opportunity.type}
                  </span>
                  <p className="mt-2 font-medium text-ink">{opportunity.title}</p>
                  <p className="mt-1 text-sm text-muted">{opportunity.description}</p>
                </div>
                <div className="shrink-0 text-right">
                  <p className="font-mono-data text-xl font-semibold text-brand-600">{match_percentage}%</p>
                  <p className="text-[10px] text-muted">match</p>
                </div>
              </div>

              <div className="mt-4 flex items-center justify-between text-xs text-muted">
                <span>{opportunity.deadline ? `Deadline: ${opportunity.deadline}` : "No deadline"}</span>
                {opportunity.link && (
                  <a href={opportunity.link} target="_blank" rel="noreferrer" className="flex items-center gap-1 font-medium text-brand-600 hover:underline">
                    View details <ExternalLink size={12} />
                  </a>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
