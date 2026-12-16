// One number in a summary at the top of a tab: "12 / 120 Shrines".
interface Props {
  label: string;
  n: string | number;
  of?: number | null;
}
export function Big({ label, n, of }: Props) {
  return (
    <div class="big">
      <b>
        {n}
        {of !== null && of !== undefined && <small class="of"> / {of}</small>}
      </b>
      <span>{label}</span>
    </div>
  );
}
