using Fiado.Api.Dtos;
using Fiado.Api.Servicios;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Filters;

namespace Fiado.Api.Controladores;

/// <summary>
/// Atrapa las ReglaNegocioException de cualquier controlador y las convierte
/// en una respuesta JSON { codigo, mensaje } con el estado HTTP correcto.
/// Así los controladores no necesitan try/catch.
/// </summary>
public class FiltroErrores : IExceptionFilter
{
    public void OnException(ExceptionContext contexto)
    {
        if (contexto.Exception is ReglaNegocioException error)
        {
            contexto.Result = new ObjectResult(new ErrorDto { Codigo = error.Codigo, Mensaje = error.Message })
            {
                StatusCode = error.EstadoHttp
            };
            contexto.ExceptionHandled = true;
        }
    }
}
