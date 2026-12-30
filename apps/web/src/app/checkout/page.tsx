import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { Alert } from "@/components/ui/alert";
import { TextLink } from "@/components/ui/link";
import { Spinner } from "@/components/ui/spinner";
import { readSessionToken } from "@/features/auth/session";
import { cartClient } from "@/features/cart/cookie";
import { CheckoutForm, type Known } from "@/features/orders/checkout-form";
import { formatDay } from "@/features/orders/format";
import { OrderSummary } from "@/features/orders/summary";
import { getDeliveryOptions } from "@/features/store/data";
import { STORE_ROUTES } from "@/features/store/routes";
import { api } from "@/lib/api/client";

export async function generateMetadata(): Promise<Metadata> {
  return {
    title: (await getTranslations("orders.checkout"))("title"),
    robots: { index: false, follow: false },
  };
}

type Props = PageProps<"/checkout">;

/** What a signed-in customer does not have to type again. */
async function known(locality: string): Promise<Known> {
  const token = await readSessionToken();
  if (!token) return {};
  const client = api(token);
  const [{ data: user }, { data: addresses }] = await Promise.all([
    client.GET("/api/v1/users/me"),
    client.GET("/api/v1/users/me/addresses"),
  ]);
  const address = addresses?.find((entry) => entry.locality_id === locality);
  return {
    email: user?.email,
    fullName: user?.full_name,
    phone: address?.phone,
    street: address?.street,
    number: address?.number,
    reference: address?.reference,
  };
}

async function Checkout({ searchParams }: Pick<Props, "searchParams">) {
  const { localidad } = await searchParams;
  const { client, headers } = await cartClient();
  const [{ data: cart }, options] = await Promise.all([
    client.GET("/api/v1/cart", { params: { header: headers } }),
    getDeliveryOptions(),
  ]);
  const t = await getTranslations("orders.checkout");
  const errors = await getTranslations("errors");
  if (!cart) return <Alert variant="danger" title={errors("INTERNAL_ERROR")} />;
  const option = options?.find((entry) => entry.id === localidad);
  // The locality and what is in the cart are chosen there.
  if (!option || !cart.lines.length || cart.removed || cart.lines.some((l) => !l.available)) {
    redirect(STORE_ROUTES.cart);
  }
  if (option.fee_cents === null || !option.next_date) {
    return (
      <>
        <Alert variant="warning" title={t("noDelivery", { locality: option.name })} />
        <TextLink href={STORE_ROUTES.cart} prefetch={false}>
          {t("back")}
        </TextLink>
      </>
    );
  }
  const free = option.free_from_cents !== null && cart.subtotal_cents >= option.free_from_cents;
  const shipping = free ? 0 : option.fee_cents;

  return (
    <div className="grid items-start gap-6 lg:grid-cols-5">
      <section
        aria-labelledby="summary"
        className="flex flex-col gap-3 rounded-lg border border-divider bg-card p-4 lg:order-last lg:col-span-2"
      >
        <h2 id="summary" className="text-xl font-bold">
          {t("summary")}
        </h2>
        <OrderSummary lines={cart.lines} subtotal={cart.subtotal_cents} shipping={shipping} />
        <p>{t("arrives", { locality: option.name, date: formatDay(option.next_date) })}</p>
        <TextLink href={STORE_ROUTES.cart} prefetch={false}>
          {t("back")}
        </TextLink>
      </section>
      <div className="lg:col-span-3">
        <CheckoutForm
          ids={{
            localityId: option.id,
            expectedTotal: String(cart.subtotal_cents + shipping),
            // A new one for each time the page is shown: sending the same form twice
            // makes one order.
            idempotencyKey: crypto.randomUUID(),
          }}
          known={await known(option.id)}
        />
      </div>
    </div>
  );
}

export default function CheckoutPage({ searchParams }: Props) {
  const t = useTranslations("orders.checkout");

  return (
    <main className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-8">
      <h1 className="text-3xl font-extrabold">{t("title")}</h1>
      <Suspense fallback={<Spinner />}>
        <Checkout searchParams={searchParams} />
      </Suspense>
    </main>
  );
}
