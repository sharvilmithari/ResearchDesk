import AuthPage, { type AuthPageProps } from "@/components/AuthPage";

export const metadata = { title: "Create an account" };

export default function SignUp(props: AuthPageProps) {
  return <AuthPage {...props} creating />;
}
