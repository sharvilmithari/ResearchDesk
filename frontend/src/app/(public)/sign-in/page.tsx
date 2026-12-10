import AuthPage, { type AuthPageProps } from "@/components/AuthPage";

export const metadata = { title: "Sign in" };

export default function SignIn(props: AuthPageProps) {
  return <AuthPage {...props} creating={false} />;
}
