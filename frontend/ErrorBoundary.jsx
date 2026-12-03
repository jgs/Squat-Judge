import {Component} from 'react';

// Un fallo de representación no debe dejar la pantalla en blanco: el historial vive en el servidor local.
export default class ErrorBoundary extends Component {
  state = {failed: false};
  static getDerivedStateFromError() {return {failed: true};}
  componentDidCatch(error) {console.error(error);}
  render() {
    if (!this.state.failed) return this.props.children;
    return <main className="app-failure" role="alert"><h1>La interfaz ha encontrado un error</h1>
      <p>El historial guardado no se ha modificado. Los borradores y anotaciones sin guardar de esta pestaña se han perdido.</p>
      <button className="primary" onClick={() => window.location.reload()}>Recargar la aplicación</button></main>;
  }
}
