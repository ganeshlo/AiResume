import { Link, Outlet } from 'react-router-dom';
import { Container, Nav, Navbar } from 'react-bootstrap';
import { APP_NAME } from '@utils/constants';

export default function PublicLayout() {
  return (
    <>
      <Navbar bg="white" expand="lg" className="border-bottom shadow-sm">
        <Container>
          <Navbar.Brand as={Link} to="/">
            <i className="bi bi-stars text-primary me-2" />
            {APP_NAME}
          </Navbar.Brand>
          <Navbar.Toggle aria-controls="public-nav" />
          <Navbar.Collapse id="public-nav" className="justify-content-end">
            <Nav>
              <Nav.Link as={Link} to="/login">Sign in</Nav.Link>
              <Nav.Link as={Link} to="/register">Get started</Nav.Link>
            </Nav>
          </Navbar.Collapse>
        </Container>
      </Navbar>
      <main className="bg-light min-vh-100 py-5">
        <Container>
          <Outlet />
        </Container>
      </main>
    </>
  );
}
