import type { ReactNode } from "react";

import { formatRupees, photoUrl } from "../api";
import type { Deduction } from "../api";

type Props = { deduction: Deduction; shareToken?: string; children?: ReactNode };

export default function DeductionItem({ deduction, shareToken, children }: Props) {
  const evidence = photoUrl({ id: deduction.photo_id }, shareToken);

  return (
    <li className="deduction">
      <a href={evidence} target="_blank" rel="noreferrer">
        <img src={evidence} alt={`Evidence for ${deduction.room_name}`} />
      </a>
      <div className="stack">
        <div className="row">
          <strong>{deduction.room_name}</strong>
          <span>{formatRupees(deduction.amount)}</span>
          <span className={`badge ${deduction.status}`}>{deduction.status}</span>
        </div>
        <p>{deduction.description}</p>
        {deduction.tenant_comment && <p className="muted">Tenant: {deduction.tenant_comment}</p>}
        {children}
      </div>
    </li>
  );
}