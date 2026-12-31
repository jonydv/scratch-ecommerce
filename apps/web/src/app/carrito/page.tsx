import type { Metadata } from "next";
import NextLink from "next/link";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { Alert } from "@/components/ui/alert";
import { buttonVariants } from "@/components/ui/button";
import { TextLink } from "@/components/ui/link";
import { NativeSelect, NativeTextField } from "@/components/ui/native-field";
import { formatPrice, Price } from "@/components/ui/price";
import { Spinner } from "@/components/ui/spinner";
import { setQuantityAction } from "@/features/cart/actions";
import { cartClient } from "@/features/cart/cookie";
import { setLocalityAction } from "@/features/store/actions";
import { getDeliveryOptions } from "@/features/store/data";
import { chosenLocality } from "@/features/store/locality";
import { Photo } from "@/features/store/photo";
import { STORE_ROUTES } from "@/features/store/routes";
import { variantName } from "@/features/store/variants";
import { LOCALE } from "@/i18n/config";

export async function generateMetadata(): Promise<Metadata> {
  return {
    title: (await getTranslations("cart"))("title"),
    robots: { index: false, follow: false },
  };
}

type Props = PageProps<"/carrito">;

// The API sends a calendar date, so it is read and written in the same zone.
const dayFormat = new Intl.DateTimeFormat(LOCALE, {
  weekday: "long",
  day: "numeric",
  month: "long",
  timeZone: "UTC",
});

async function Delivery({
  subtotal,
  ready,
}: {
  subtotal: number;
  /** Everything in the cart can be bought. */
  ready: boolean;
}) {
  const options = await getDeliveryOptions();
  const t = await getTranslations("cart");
  if (!options?.length) return null;
  const chosen = await chosenLocality(options);

  return (
    <div className="flex flex-col gap-3">
      <form action={setLocalityAction} className="flex items-end gap-2">
        <NativeSelect
          key={chosen?.id}
          label={t("locality")}
          name="localityId"
          defaultValue={chosen?.id ?? ""}
          options={[
            { value: "", label: t("chooseLocality") },
            ...options.map((option) => ({ value: option.id, label: option.name })),
          ]}
        />
        <button type="submit" className={buttonVariants({ variant: "secondary" })}>
          {t("see")}
        </button>
      </form>
      {chosen && (
        <div role="status" className="flex flex-col gap-1">
          <p>
            {t("shippingCost")}{" "}
            {chosen.free_from_cents !== null && subtotal >= chosen.free_from_cents ? (
              <strong>{t("free")}</strong>
            ) : chosen.fee_cents === null ? (
              t("feePending")
            ) : (
              <Price cents={chosen.fee_cents} />
            )}
          </p>
          {chosen.free_from_cents !== null && subtotal < chosen.free_from_cents && (
            <p className="text-sm text-text-muted">
              {t("freeFrom", { amount: formatPrice(chosen.free_from_cents) })}
            </p>
          )}
          {chosen.next_date && (
            <p>{t("nextDate", { date: dayFormat.format(new Date(chosen.next_date)) })}</p>
          )}
        </div>
      )}
      {!chosen && <p>{t("chooseToContinue")}</p>}
      {chosen && chosen.fee_cents !== null && ready && (
        <NextLink
          href={STORE_ROUTES.checkout(chosen.id)}
          prefetch={false}
          className={buttonVariants()}
        >
          {t("continue")}
        </NextLink>
      )}
      <p className="text-sm text-text-muted">{t("outsideArea")}</p>
    </div>
  );
}

async function Cart({ searchParams }: Pick<Props, "searchParams">) {
  const { error } = await searchParams;
  const { client, headers } = await cartClient();
  const { data } = await client.GET("/api/v1/cart", { params: { header: headers } });
  const t = await getTranslations("cart");
  const errors = await getTranslations("errors");
  if (!data) return <Alert variant="danger" title={errors("INTERNAL_ERROR")} />;

  return (
    <>
      {typeof error === "string" && errors.has(error as "INTERNAL_ERROR") && (
        <Alert variant="danger" title={errors(error as "INTERNAL_ERROR")} />
      )}
      {data.removed > 0 && <Alert variant="warning" title={t("removed", { n: data.removed })} />}
      {data.lines.length === 0 ? (
        <>
          <p>{t("empty")}</p>
          <TextLink href={STORE_ROUTES.products} prefetch={false}>
            {t("seeProducts")}
          </TextLink>
        </>
      ) : (
        <div className="grid items-start gap-6 lg:grid-cols-5">
          <ul className="flex flex-col divide-y divide-divider rounded-lg border border-divider bg-card px-4 lg:col-span-3">
            {data.lines.map((line) => {
              const name = [line.product_name, variantName(line.option_values)]
                .filter(Boolean)
                .join(", ");
              return (
                <li key={line.variant_id} className="flex gap-4 py-4">
                  <div className="w-16 shrink-0">
                    <Photo imageKey={line.image_key} alt="" className="rounded-md" />
                  </div>
                  <div className="flex flex-1 flex-col gap-2">
                    <h2 className="font-semibold">
                      <TextLink href={STORE_ROUTES.product(line.product_slug)} prefetch={false}>
                        {name}
                      </TextLink>
                    </h2>
                    <p>
                      <Price cents={line.total_cents} className="font-semibold" />
                    </p>
                    {!line.available && <p className="text-danger">{t("notEnough")}</p>}
                    <form action={setQuantityAction} className="flex flex-wrap items-end gap-2">
                      <input type="hidden" name="variantId" value={line.variant_id} />
                      <div className="w-16">
                        <NativeTextField
                          key={line.quantity}
                          label={t("quantity")}
                          name="quantity"
                          type="number"
                          min={1}
                          max={20}
                          defaultValue={line.quantity}
                          required
                        />
                      </div>
                      <button type="submit" className={buttonVariants({ variant: "secondary" })}>
                        {t("update")}
                        <span className="sr-only"> {name}</span>
                      </button>
                      <button
                        type="submit"
                        name="remove"
                        value="0"
                        formNoValidate
                        className={buttonVariants({ variant: "ghost" })}
                      >
                        {t("remove")}
                        <span className="sr-only"> {name}</span>
                      </button>
                    </form>
                  </div>
                </li>
              );
            })}
          </ul>
          <div className="flex flex-col gap-4 rounded-lg border border-divider bg-card p-4 lg:sticky lg:top-header lg:col-span-2">
            <p className="flex justify-between gap-4 font-display text-2xl font-bold">
              <span>{t("subtotal")}</span>
              <Price cents={data.subtotal_cents} />
            </p>
            <Delivery
              subtotal={data.subtotal_cents}
              ready={data.removed === 0 && data.lines.every((line) => line.available)}
            />
          </div>
        </div>
      )}
    </>
  );
}

export default function CartPage({ searchParams }: Props) {
  const t = useTranslations("cart");

  return (
    <main className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-8">
      <h1 className="text-3xl font-extrabold">{t("title")}</h1>
      <Suspense fallback={<Spinner />}>
        <Cart searchParams={searchParams} />
      </Suspense>
    </main>
  );
}
