package vn.oralexam.backend.controller;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.mock;

import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.web.server.ResponseStatusException;
import vn.oralexam.backend.repository.CourseRepository;

class AiAccessControllerTest {
    private final AiAccessController controller = new AiAccessController(mock(CourseRepository.class));

    private static Authentication auth(String userId, String... roles) {
        var authorities = List.of(roles).stream()
                .map(role -> new SimpleGrantedAuthority("ROLE_" + role))
                .toList();
        return new UsernamePasswordAuthenticationToken(userId, null, authorities);
    }

    @Test
    void speechAllowsValidUsersAndReturnsUserId() {
        assertEquals(
                Map.of("role", "student", "userId", "stu-1"),
                controller.authorize("speech", null, auth("stu-1", "STUDENT")));
        assertEquals(
                Map.of("role", "instructor", "userId", "ins-1"),
                controller.authorize("speech", null, auth("ins-1", "INSTRUCTOR")));
        assertEquals(
                Map.of("role", "admin", "userId", "adm-1"),
                controller.authorize("speech", null, auth("adm-1", "ADMIN")));
    }

    @Test
    void speechRejectsUnknownRole() {
        ResponseStatusException ex = assertThrows(
                ResponseStatusException.class,
                () -> controller.authorize("speech", null, auth("guest-1", "GUEST")));
        assertEquals(HttpStatus.FORBIDDEN, ex.getStatusCode());
    }

    @Test
    void internalAllowsOnlyAiInternalRole() {
        assertEquals(
                Map.of("role", "internal", "userId", "svc-backend"),
                controller.authorize("internal", null, auth("svc-backend", "AI_INTERNAL")));
        ResponseStatusException ex = assertThrows(
                ResponseStatusException.class,
                () -> controller.authorize("internal", null, auth("stu-1", "STUDENT")));
        assertEquals(HttpStatus.FORBIDDEN, ex.getStatusCode());
    }

    @Test
    void unknownOperationIsForbidden() {
        ResponseStatusException ex = assertThrows(
                ResponseStatusException.class,
                () -> controller.authorize("unknown", null, auth("stu-1", "STUDENT")));
        assertEquals(HttpStatus.FORBIDDEN, ex.getStatusCode());
    }
}
