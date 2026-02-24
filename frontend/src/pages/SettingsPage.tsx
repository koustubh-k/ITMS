import { useEffect, useMemo, useState } from "react";
import { Plus, Save, Settings2, Trash2, UserCog, Users } from "lucide-react";

import { authApi, internsApi, matchingApi, teamsApi } from "@/lib/api";
import { GlowCard } from "@/components/aceternity/GlowCard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuthStore } from "@/store/authStore";

type SkillRow = {
  name: string;
  proficiency: "beginner" | "intermediate" | "advanced";
};

type TeamForm = {
  name: string;
  description: string;
  max_capacity: number;
  team_lead_id: string;
  required_skills_text: string;
};

const emptyTeamForm: TeamForm = {
  name: "",
  description: "",
  max_capacity: 6,
  team_lead_id: "",
  required_skills_text: "",
};

function toRequiredSkills(input: string) {
  return input
    .split(",")
    .map((name) => name.trim())
    .filter(Boolean)
    .map((name, index) => ({ name, min_proficiency: "intermediate", priority: index + 1 }));
}

export default function SettingsPage() {
  const { user, fetchUser } = useAuthStore();
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [fullName, setFullName] = useState("");

  const [internSkills, setInternSkills] = useState<SkillRow[]>([]);
  const [bio, setBio] = useState("");
  const [domain, setDomain] = useState("");
  const [experienceLevel, setExperienceLevel] = useState("fresher");
  const [interestsText, setInterestsText] = useState("");
  const [availabilityDays, setAvailabilityDays] = useState(5);
  const [availabilityHours, setAvailabilityHours] = useState(6);
  const [availabilityTimezone, setAvailabilityTimezone] = useState("Asia/Kolkata");
  const [internSuggestions, setInternSuggestions] = useState<any[]>([]);
  const [internTeams, setInternTeams] = useState<any[]>([]);

  const [teams, setTeams] = useState<any[]>([]);
  const [teamDetails, setTeamDetails] = useState<any>(null);
  const [selectedTeamId, setSelectedTeamId] = useState<string>("");
  const [teamForm, setTeamForm] = useState<TeamForm>(emptyTeamForm);
  const [availableInterns, setAvailableInterns] = useState<any[]>([]);
  const [leadUsers, setLeadUsers] = useState<any[]>([]);
  const [selectedMemberInternId, setSelectedMemberInternId] = useState("");
  const [selectedInternId, setSelectedInternId] = useState("");
  const [selectedInternDetails, setSelectedInternDetails] = useState<any>(null);
  const [selectedInternMatches, setSelectedInternMatches] = useState<any[]>([]);

  const isIntern = user?.role === "intern";
  const isLead = user?.role === "team_lead";
  const isAdmin = user?.role === "admin";

  const resetMessages = () => {
    setError(null);
    setSuccess(null);
  };

  const loadTeamDetails = async (teamId: string) => {
    if (!teamId) {
      setTeamDetails(null);
      setSelectedMemberInternId("");
      return;
    }
    const response = await teamsApi.getById(teamId);
    const detail = response.data;
    setTeamDetails(detail);
    setSelectedMemberInternId("");
    setTeamForm({
      name: detail.name || "",
      description: detail.description || "",
      max_capacity: Number(detail.max_capacity || 6),
      team_lead_id: detail.team_lead_id || "",
      required_skills_text: (detail.required_skills || []).map((skill: any) => skill.name).join(", "),
    });
  };

  const loadInternSettings = async () => {
    const profileResponse = await internsApi.getMe();
    const profile = profileResponse.data;
    setBio(profile.bio || "");
    setDomain(profile.domain || "");
    setExperienceLevel(profile.experience_level || "fresher");
    setInterestsText((profile.interests || []).join(", "));
    setInternSkills(
      (profile.skills || []).map((skill: any) => ({
        name: skill.name || "",
        proficiency: (skill.proficiency || "beginner") as SkillRow["proficiency"],
      })),
    );
    setAvailabilityDays(Number(profile.availability?.days_per_week || 5));
    setAvailabilityHours(Number(profile.availability?.hours_per_day || 6));
    setAvailabilityTimezone(profile.availability?.timezone || "Asia/Kolkata");

    if (profile.id) {
      const suggestionsResponse = await matchingApi.getInternMatches(profile.id, 6);
      setInternSuggestions(suggestionsResponse.data || []);
    } else {
      setInternSuggestions([]);
    }
    if (user?.id) {
      const teamsResponse = await teamsApi.getInternTeams(user.id);
      setInternTeams(teamsResponse.data?.teams || []);
    }
  };

  const loadLeadOrAdminSettings = async () => {
    const internsRequest = isAdmin ? internsApi.list() : internsApi.list({ status_filter: "available" });
    const [teamResponse, internsResponse] = await Promise.all([
      isLead ? teamsApi.listMine() : teamsApi.list(),
      internsRequest,
    ]);
    const loadedTeams = teamResponse.data || [];
    setTeams(loadedTeams);
    setAvailableInterns(internsResponse.data || []);

    if (isAdmin) {
      const leadsResponse = await authApi.listUsers({ role: "team_lead", limit: 200 });
      setLeadUsers(leadsResponse.data || []);
    } else {
      setLeadUsers([]);
    }

    const firstTeamId = loadedTeams[0]?.id || "";
    setSelectedTeamId(firstTeamId);
    if (firstTeamId) {
      await loadTeamDetails(firstTeamId);
    } else {
      setTeamDetails(null);
      setTeamForm(emptyTeamForm);
    }
  };

  const loadSettings = async () => {
    if (!user) return;
    setLoading(true);
    resetMessages();
    try {
      setFullName(user.full_name || "");
      if (isIntern) {
        await loadInternSettings();
      } else {
        await loadLeadOrAdminSettings();
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to load settings");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSettings();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.id, user?.role]);

  useEffect(() => {
    if (!isAdmin || !selectedInternId) {
      setSelectedInternDetails(null);
      setSelectedInternMatches([]);
      return;
    }
    (async () => {
      try {
        const [profileResponse, matchesResponse] = await Promise.all([
          internsApi.getById(selectedInternId),
          matchingApi.getInternMatches(selectedInternId, 5),
        ]);
        setSelectedInternDetails(profileResponse.data);
        setSelectedInternMatches(matchesResponse.data || []);
      } catch {
        setSelectedInternDetails(null);
        setSelectedInternMatches([]);
      }
    })();
  }, [isAdmin, selectedInternId]);

  const saveProfileName = async () => {
    resetMessages();
    setSaving(true);
    try {
      await authApi.updateMe({ full_name: fullName.trim() });
      await fetchUser(true);
      setSuccess("Profile name updated");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to update profile name");
    } finally {
      setSaving(false);
    }
  };

  const saveInternProfile = async () => {
    if (!isIntern) return;
    resetMessages();
    setSaving(true);
    try {
      await authApi.updateMe({ full_name: fullName.trim() });
      await fetchUser(true);
      await internsApi.updateMe({
        bio: bio.trim() || null,
        domain: domain.trim() || null,
        experience_level: experienceLevel,
        interests: interestsText
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean),
        skills: internSkills.filter((skill) => skill.name.trim()),
        availability: {
          days_per_week: availabilityDays,
          hours_per_day: availabilityHours,
          timezone: availabilityTimezone.trim() || "Asia/Kolkata",
        },
      });
      setSuccess("Intern settings saved");
      await loadInternSettings();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to save intern settings");
    } finally {
      setSaving(false);
    }
  };

  const saveTeam = async () => {
    if (!selectedTeamId) return;
    resetMessages();
    setSaving(true);
    try {
      await teamsApi.update(selectedTeamId, {
        name: teamForm.name.trim(),
        description: teamForm.description.trim() || null,
        max_capacity: Number(teamForm.max_capacity || 1),
        team_lead_id: teamForm.team_lead_id || null,
        required_skills: toRequiredSkills(teamForm.required_skills_text),
      });
      setSuccess("Team updated");
      await loadLeadOrAdminSettings();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to update team");
    } finally {
      setSaving(false);
    }
  };

  const createTeam = async () => {
    if (!isAdmin) return;
    resetMessages();
    setSaving(true);
    try {
      await teamsApi.create({
        name: teamForm.name.trim(),
        description: teamForm.description.trim() || null,
        max_capacity: Number(teamForm.max_capacity || 1),
        team_lead_id: teamForm.team_lead_id || null,
        required_skills: toRequiredSkills(teamForm.required_skills_text),
      });
      setSuccess("Team created");
      await loadLeadOrAdminSettings();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to create team");
    } finally {
      setSaving(false);
    }
  };

  const deleteTeam = async () => {
    if (!isAdmin || !selectedTeamId) return;
    resetMessages();
    setSaving(true);
    try {
      await teamsApi.delete(selectedTeamId);
      setSuccess("Team deleted");
      await loadLeadOrAdminSettings();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to delete team");
    } finally {
      setSaving(false);
    }
  };

  const addMemberToTeam = async () => {
    if (!selectedTeamId || !selectedMemberInternId) return;
    resetMessages();
    setSaving(true);
    try {
      await teamsApi.addMember(selectedTeamId, selectedMemberInternId);
      setSuccess("Intern added to team");
      setSelectedMemberInternId("");
      await loadTeamDetails(selectedTeamId);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to add member");
    } finally {
      setSaving(false);
    }
  };

  const removeMemberFromTeam = async (internProfileId: string) => {
    if (!selectedTeamId || !internProfileId) return;
    resetMessages();
    setSaving(true);
    try {
      await teamsApi.removeMember(selectedTeamId, internProfileId);
      setSuccess("Member removed");
      await loadTeamDetails(selectedTeamId);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to remove member");
    } finally {
      setSaving(false);
    }
  };

  const availableToAdd = useMemo(() => {
    if (!teamDetails) return availableInterns;
    const already = new Set((teamDetails.members || []).map((member: any) => member.intern_profile_id));
    return availableInterns.filter((intern: any) => !already.has(intern.id));
  }, [availableInterns, teamDetails]);

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-cyan-100 bg-gradient-to-r from-cyan-50 via-white to-emerald-50 p-6">
        <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight text-slate-900">
          <Settings2 className="h-6 w-6 text-cyan-600" />
          Settings
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Update your profile and manage role-specific configuration.
        </p>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}
      {success && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{success}</div>}

      {loading ? (
        <GlowCard>
          <p className="text-sm text-slate-600">Loading settings...</p>
        </GlowCard>
      ) : (
        <>
          <GlowCard>
            <div className="mb-3 flex items-center gap-2">
              <UserCog className="h-4 w-4 text-cyan-600" />
              <h2 className="font-semibold">My Profile</h2>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              <div>
                <Label htmlFor="fullName">Full Name</Label>
                <Input id="fullName" value={fullName} onChange={(event) => setFullName(event.target.value)} />
              </div>
              <div>
                <Label>Email</Label>
                <Input value={user?.email || ""} disabled />
              </div>
            </div>
            <div className="mt-3">
              <Button onClick={saveProfileName} disabled={saving || !fullName.trim()}>
                <Save className="mr-1 h-4 w-4" />
                Save Name
              </Button>
            </div>
          </GlowCard>

          {isIntern && (
            <div className="grid gap-6 lg:grid-cols-3">
              <div className="space-y-4 lg:col-span-2">
                <GlowCard>
                  <h2 className="mb-3 font-semibold">Intern Profile Settings</h2>
                  <div className="space-y-3">
                    <div>
                      <Label>Bio</Label>
                      <textarea
                        value={bio}
                        onChange={(event) => setBio(event.target.value)}
                        className="mt-1 min-h-20 w-full rounded-md border border-slate-300 p-2 text-sm"
                      />
                    </div>
                    <div className="grid gap-3 md:grid-cols-3">
                      <div>
                        <Label>Domain</Label>
                        <Input value={domain} onChange={(event) => setDomain(event.target.value)} />
                      </div>
                      <div>
                        <Label>Experience</Label>
                        <select
                          value={experienceLevel}
                          onChange={(event) => setExperienceLevel(event.target.value)}
                          className="mt-1 h-10 w-full rounded-md border border-slate-300 bg-white px-3 text-sm"
                        >
                          <option value="fresher">Fresher</option>
                          <option value="junior">Junior</option>
                          <option value="mid">Mid</option>
                        </select>
                      </div>
                      <div>
                        <Label>Interests (comma)</Label>
                        <Input value={interestsText} onChange={(event) => setInterestsText(event.target.value)} />
                      </div>
                    </div>
                    <div className="grid gap-3 md:grid-cols-3">
                      <div>
                        <Label>Days/Week</Label>
                        <Input
                          type="number"
                          min={1}
                          max={7}
                          value={availabilityDays}
                          onChange={(event) => setAvailabilityDays(Number(event.target.value || 1))}
                        />
                      </div>
                      <div>
                        <Label>Hours/Day</Label>
                        <Input
                          type="number"
                          min={1}
                          max={24}
                          value={availabilityHours}
                          onChange={(event) => setAvailabilityHours(Number(event.target.value || 1))}
                        />
                      </div>
                      <div>
                        <Label>Timezone</Label>
                        <Input value={availabilityTimezone} onChange={(event) => setAvailabilityTimezone(event.target.value)} />
                      </div>
                    </div>
                    <div>
                      <div className="mb-2 flex items-center justify-between">
                        <Label>Skills</Label>
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() =>
                            setInternSkills((state) => [...state, { name: "", proficiency: "beginner" }])
                          }
                        >
                          <Plus className="mr-1 h-4 w-4" />
                          Add Skill
                        </Button>
                      </div>
                      <div className="space-y-2">
                        {internSkills.map((skill, index) => (
                          <div key={`${skill.name}-${index}`} className="grid gap-2 md:grid-cols-[1fr_180px_auto]">
                            <Input
                              value={skill.name}
                              onChange={(event) =>
                                setInternSkills((state) =>
                                  state.map((row, rowIndex) =>
                                    rowIndex === index ? { ...row, name: event.target.value } : row,
                                  ),
                                )
                              }
                              placeholder="Skill name"
                            />
                            <select
                              value={skill.proficiency}
                              onChange={(event) =>
                                setInternSkills((state) =>
                                  state.map((row, rowIndex) =>
                                    rowIndex === index
                                      ? {
                                          ...row,
                                          proficiency: event.target.value as SkillRow["proficiency"],
                                        }
                                      : row,
                                  ),
                                )
                              }
                              className="h-10 rounded-md border border-slate-300 bg-white px-3 text-sm"
                            >
                              <option value="beginner">Beginner</option>
                              <option value="intermediate">Intermediate</option>
                              <option value="advanced">Advanced</option>
                            </select>
                            <Button
                              type="button"
                              variant="outline"
                              onClick={() =>
                                setInternSkills((state) => state.filter((_, rowIndex) => rowIndex !== index))
                              }
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </div>
                        ))}
                        {internSkills.length === 0 && (
                          <p className="text-xs text-slate-500">No skills added yet.</p>
                        )}
                      </div>
                    </div>
                  </div>
                  <div className="mt-4">
                    <Button onClick={saveInternProfile} disabled={saving}>
                      <Save className="mr-1 h-4 w-4" />
                      Save Intern Settings
                    </Button>
                  </div>
                </GlowCard>
              </div>
              <div className="space-y-4">
                <GlowCard>
                  <h3 className="mb-2 text-sm font-semibold text-slate-900">Current Teams</h3>
                  {internTeams.length === 0 ? (
                    <p className="text-xs text-slate-500">No active team memberships.</p>
                  ) : (
                    <div className="space-y-2">
                      {internTeams.map((team: any) => (
                        <div key={team._id || team.name} className="rounded-md border border-slate-200 bg-slate-50 p-2">
                          <p className="text-sm font-medium text-slate-800">{team.name}</p>
                          <p className="text-xs text-slate-500">{team.domain || "No domain"}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </GlowCard>

                <GlowCard>
                  <h3 className="mb-2 text-sm font-semibold text-slate-900">Suggested Teams</h3>
                  {internSuggestions.length === 0 ? (
                    <p className="text-xs text-slate-500">No suggestions available.</p>
                  ) : (
                    <div className="space-y-2">
                      {internSuggestions.map((match: any) => (
                        <div key={match.team_id} className="rounded-md border border-cyan-100 bg-cyan-50/60 p-2">
                          <p className="text-sm font-medium text-slate-800">{match.team_name}</p>
                          <p className="text-xs text-slate-600">
                            Score <strong>{match.match_score ?? 0}</strong> • {match.match_reason}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </GlowCard>
              </div>
            </div>
          )}

          {(isLead || isAdmin) && (
            <div className="grid gap-6 lg:grid-cols-3">
              <div className="space-y-4 lg:col-span-2">
                <GlowCard>
                  <div className="mb-3 flex items-center justify-between">
                    <h2 className="flex items-center gap-2 font-semibold">
                      <Users className="h-4 w-4 text-cyan-600" />
                      Team Settings
                    </h2>
                    <div className="flex items-center gap-2">
                      <select
                        value={selectedTeamId}
                        onChange={async (event) => {
                          const teamId = event.target.value;
                          setSelectedTeamId(teamId);
                          await loadTeamDetails(teamId);
                        }}
                        className="h-9 rounded-md border border-slate-300 bg-white px-3 text-sm"
                      >
                        {teams.map((team) => (
                          <option key={team.id} value={team.id}>
                            {team.name}
                          </option>
                        ))}
                      </select>
                      {isAdmin && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            setSelectedTeamId("");
                            setTeamDetails(null);
                            setTeamForm(emptyTeamForm);
                          }}
                        >
                          <Plus className="mr-1 h-4 w-4" />
                          New
                        </Button>
                      )}
                    </div>
                  </div>

                  <div className="space-y-3">
                    <div className="grid gap-3 md:grid-cols-2">
                      <div>
                        <Label>Team Name</Label>
                        <Input
                          value={teamForm.name}
                          onChange={(event) => setTeamForm((state) => ({ ...state, name: event.target.value }))}
                        />
                      </div>
                      <div>
                        <Label>Max Capacity</Label>
                        <Input
                          type="number"
                          min={1}
                          max={20}
                          value={teamForm.max_capacity}
                          onChange={(event) =>
                            setTeamForm((state) => ({ ...state, max_capacity: Number(event.target.value || 1) }))
                          }
                        />
                      </div>
                    </div>

                    {isAdmin && (
                      <div>
                        <Label>Team Lead</Label>
                        <select
                          value={teamForm.team_lead_id}
                          onChange={(event) => setTeamForm((state) => ({ ...state, team_lead_id: event.target.value }))}
                          className="mt-1 h-10 w-full rounded-md border border-slate-300 bg-white px-3 text-sm"
                        >
                          <option value="">Unassigned</option>
                          {leadUsers.map((lead) => (
                            <option key={lead.id} value={lead.id}>
                              {lead.full_name} ({lead.email})
                            </option>
                          ))}
                        </select>
                      </div>
                    )}

                    <div>
                      <Label>Description</Label>
                      <textarea
                        value={teamForm.description}
                        onChange={(event) => setTeamForm((state) => ({ ...state, description: event.target.value }))}
                        className="mt-1 min-h-20 w-full rounded-md border border-slate-300 p-2 text-sm"
                      />
                    </div>
                    <div>
                      <Label>Required Skills (comma separated)</Label>
                      <Input
                        value={teamForm.required_skills_text}
                        onChange={(event) =>
                          setTeamForm((state) => ({ ...state, required_skills_text: event.target.value }))
                        }
                      />
                    </div>
                  </div>

                  <div className="mt-4 flex flex-wrap gap-2">
                    {selectedTeamId ? (
                      <Button onClick={saveTeam} disabled={saving || !teamForm.name.trim()}>
                        <Save className="mr-1 h-4 w-4" />
                        Save Team
                      </Button>
                    ) : (
                      isAdmin && (
                        <Button onClick={createTeam} disabled={saving || !teamForm.name.trim()}>
                          <Plus className="mr-1 h-4 w-4" />
                          Create Team
                        </Button>
                      )
                    )}
                    {isAdmin && selectedTeamId && (
                      <Button variant="outline" onClick={deleteTeam} disabled={saving}>
                        <Trash2 className="mr-1 h-4 w-4" />
                        Delete Team
                      </Button>
                    )}
                  </div>
                </GlowCard>

                {selectedTeamId && (
                  <GlowCard>
                    <h3 className="mb-3 text-sm font-semibold text-slate-900">Team Members</h3>
                    <div className="mb-3 flex gap-2">
                      <select
                        value={selectedMemberInternId}
                        onChange={(event) => setSelectedMemberInternId(event.target.value)}
                        className="h-10 flex-1 rounded-md border border-slate-300 bg-white px-3 text-sm"
                      >
                        <option value="">Select intern to add</option>
                        {availableToAdd.map((intern: any) => (
                          <option key={intern.id} value={intern.id}>
                            {intern.full_name || intern.email}
                          </option>
                        ))}
                      </select>
                      <Button onClick={addMemberToTeam} disabled={saving || !selectedMemberInternId}>
                        Add Member
                      </Button>
                    </div>
                    <div className="space-y-2">
                      {(teamDetails?.members || []).map((member: any) => (
                        <div key={member.user_id} className="flex items-center justify-between rounded-md border border-slate-200 bg-slate-50 p-2">
                          <div>
                            <p className="text-sm font-medium text-slate-900">{member.full_name || member.email}</p>
                            <p className="text-xs text-slate-500">{member.email}</p>
                          </div>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => removeMemberFromTeam(member.intern_profile_id)}
                            disabled={saving || !member.intern_profile_id}
                          >
                            Remove
                          </Button>
                        </div>
                      ))}
                      {(teamDetails?.members || []).length === 0 && (
                        <p className="text-xs text-slate-500">No active members in this team.</p>
                      )}
                    </div>
                  </GlowCard>
                )}
              </div>

              {isAdmin && (
                <div className="space-y-4">
                  <GlowCard>
                    <h3 className="mb-2 text-sm font-semibold text-slate-900">Intern Inspector</h3>
                    <select
                      value={selectedInternId}
                      onChange={(event) => setSelectedInternId(event.target.value)}
                      className="h-10 w-full rounded-md border border-slate-300 bg-white px-3 text-sm"
                    >
                      <option value="">Select intern</option>
                      {availableInterns.map((intern: any) => (
                        <option key={intern.id} value={intern.id}>
                          {intern.full_name || intern.email}
                        </option>
                      ))}
                    </select>
                    {selectedInternDetails && (
                      <div className="mt-3 space-y-1 text-xs text-slate-700">
                        <p>
                          <strong>Name:</strong> {selectedInternDetails.full_name}
                        </p>
                        <p>
                          <strong>Status:</strong> {selectedInternDetails.status}
                        </p>
                        <p>
                          <strong>Profile:</strong> {selectedInternDetails.profile_status}
                        </p>
                        <div className="flex flex-wrap gap-1 pt-1">
                          {(selectedInternDetails.skills || []).slice(0, 8).map((skill: any, index: number) => (
                            <Badge key={`${skill.name}-${index}`} variant="outline">
                              {skill.name}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </GlowCard>

                  <GlowCard>
                    <h3 className="mb-2 text-sm font-semibold text-slate-900">Team Suggestions</h3>
                    {selectedInternMatches.length === 0 ? (
                      <p className="text-xs text-slate-500">No suggestions for selected intern.</p>
                    ) : (
                      <div className="space-y-2">
                        {selectedInternMatches.map((match: any) => (
                          <div key={match.team_id} className="rounded-md border border-cyan-100 bg-cyan-50/60 p-2">
                            <p className="text-sm font-medium text-slate-900">{match.team_name}</p>
                            <p className="text-xs text-slate-600">
                              Score <strong>{match.match_score ?? 0}</strong>
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </GlowCard>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
