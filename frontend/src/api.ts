export type Kind = "move_in" | "move_out";
export type Condition = "good" | "fair" | "damaged";
export type Status = "draft" | "awaiting_landlord" | "signed";
export type DeductionStatus = "proposed" | "accepted" | "disputed";

export type User = { id: number; email: string; email_verified_at: string | null };
export type Flat = {
  id: number;
  name: string;
  address: string;
  city: string;
  deposit_amount: number | null;
  created_at: string;
};
export type ReportSummary = { id: number; kind: Kind; status: Status; created_at: string };
export type FlatDetail = Flat & { reports: ReportSummary[] };
export type Photo = { id: number; original_name: string; size_bytes: number; sha256: string; uploaded_at: string };
export type Room = {
  id: number;
  name: string;
  position: number;
  condition: Condition;
  notes: string;
  photos: Photo[];
};
export type Report = ReportSummary & {
  flat_id: number;
  flat: Flat;
  signed_at: string | null;
  tenant_name: string | null;
  tenant_signed_at: string | null;
  landlord_name: string | null;
  landlord_email: string | null;
  landlord_link_expires_at: string | null;
  content_hash: string | null;
  rooms: Room[];
};
export type Verify = {
  ok: boolean;
  report_matches: boolean;
  stored_hash: string;
  current_hash: string;
  photos_checked: number;
  changed_photo_ids: number[];
};
export type ComparisonRow = { name: string; move_in: Room | null; move_out: Room | null; got_worse: boolean };
export type Comparison = {
  flat: Flat;
  move_in: ReportSummary;
  move_out: ReportSummary;
  rows: ComparisonRow[];
  rooms_worse: number;
};
export type Deduction = {
  id: number;
  room_id: number;
  room_name: string;
  photo_id: number;
  description: string;
  amount: number;
  status: DeductionStatus;
  tenant_comment: string;
  created_at: string;
};
export type Settlement = {
  flat: Flat;
  move_out_report_id: number;
  deposit_amount: number | null;
  deductions: Deduction[];
  worse_rooms: Room[];
  total_proposed: number;
  total_accepted: number;
  total_disputed: number;
  refund: number | null;
};

export const KIND_LABEL: Record<Kind, string> = { move_in: "Move-in", move_out: "Move-out" };
export const STATUS_LABEL: Record<Status, string> = {
  draft: "draft",
  awaiting_landlord: "waiting for landlord",
  signed: "signed",
};
export const CONDITIONS: Condition[] = ["good", "fair", "damaged"];

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

type ValidationItem = { loc?: (string | number)[]; msg?: string };

function errorMessage(data: unknown, status: number): string {
  const detail = (data as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return (detail as ValidationItem[])
      .map((item) => {
        const field = item.loc ? item.loc[item.loc.length - 1] : "";
        return field ? `${field}: ${item.msg}` : (item.msg ?? "");
      })
      .join("; ");
  }
  return `Request failed (${status})`;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const jsonHeader: Record<string, string> =
    typeof options.body === "string" ? { "Content-Type": "application/json" } : {};
  const response = await fetch(`/api${path}`, {
    ...options,
    headers: { ...jsonHeader, ...options.headers },
  });
  if (response.status === 204) return undefined as T;

  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, errorMessage(data, response.status));
  return data as T;
}

const post = (body: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(body) });

export const api = {
  me: () => request<User>("/auth/me"),
  signup: (email: string, password: string) => request<User>("/auth/signup", post({ email, password })),
  login: (email: string, password: string) => request<User>("/auth/login", post({ email, password })),
  logout: () => request<void>("/auth/logout", { method: "POST" }),
  verifyEmail: (token: string) => request<User>("/auth/verify-email", post({ token })),
  resendVerification: (email: string) => request<{ detail: string }>("/auth/resend-verification", post({ email })),

  listFlats: () => request<FlatDetail[]>("/flats"),
  createFlat: (body: { name: string; address: string; city: string; deposit_amount: number | null }) =>
    request<Flat>("/flats", post(body)),
  getFlat: (id: number) => request<FlatDetail>(`/flats/${id}`),
  getComparison: (flatId: number) => request<Comparison>(`/flats/${flatId}/comparison`),
  getSettlement: (flatId: number) => request<Settlement>(`/flats/${flatId}/settlement`),

  createReport: (flatId: number, kind: Kind) => request<Report>(`/flats/${flatId}/reports`, post({ kind })),
  getReport: (id: number) => request<Report>(`/reports/${id}`),

  addRoom: (reportId: number, body: { name: string; condition: Condition; notes: string }) =>
    request<Room>(`/reports/${reportId}/rooms`, post(body)),
  updateRoom: (roomId: number, body: { condition?: Condition; notes?: string }) =>
    request<Room>(`/rooms/${roomId}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteRoom: (roomId: number) => request<void>(`/rooms/${roomId}`, { method: "DELETE" }),

  uploadPhoto: (roomId: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<Photo>(`/rooms/${roomId}/photos`, { method: "POST", body: form });
  },
  deletePhoto: (photoId: number) => request<void>(`/photos/${photoId}`, { method: "DELETE" }),

  submitReport: (reportId: number, name: string, landlordEmail: string) =>
    request<Report>(`/reports/${reportId}/submit`, post({ name, landlord_email: landlordEmail })),
  resendLink: (reportId: number) => request<Report>(`/reports/${reportId}/resend-link`, { method: "POST" }),
  reopenReport: (reportId: number) => request<Report>(`/reports/${reportId}/reopen`, { method: "POST" }),
  verifyReport: (reportId: number) => request<Verify>(`/reports/${reportId}/verify`),

  getShared: (token: string) => request<Report>(`/share/${encodeURIComponent(token)}`),
  signShared: (token: string, name: string) =>
    request<Report>(`/share/${encodeURIComponent(token)}/sign`, post({ name })),

  getSharedSettlement: (token: string) => request<Settlement>(`/share/${encodeURIComponent(token)}/settlement`),
  proposeDeduction: (
    token: string,
    body: { room_id: number; photo_id: number; description: string; amount: number },
  ) => request<Deduction>(`/share/${encodeURIComponent(token)}/deductions`, post(body)),
  withdrawDeduction: (token: string, deductionId: number) =>
    request<void>(`/share/${encodeURIComponent(token)}/deductions/${deductionId}`, { method: "DELETE" }),
  respondToDeduction: (deductionId: number, decision: "accepted" | "disputed", comment: string) =>
    request<Deduction>(`/deductions/${deductionId}/respond`, post({ decision, comment })),
};

export function photoUrl(photo: { id: number }, shareToken?: string) {
  if (shareToken) return `/api/share/${encodeURIComponent(shareToken)}/photos/${photo.id}/file`;
  return `/api/photos/${photo.id}/file`;
}

export const formatDate = (value: string | null) => (value ? new Date(value).toLocaleString() : "");
export const formatRupees = (amount: number) => `₹${amount.toLocaleString("en-IN")}`;